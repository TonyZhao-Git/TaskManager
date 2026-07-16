# TaskManager 监控告警系统 — 本地部署操作文档

> 适用场景：你已经在 Linux 服务器上手动部署了 Prometheus + Grafana + Alertmanager（目录形式，非 systemd），现在需要将 TaskManager 项目接入现有监控体系。

---

## 你的服务器实际结构

| 组件 | 路径 | 说明 |
|------|------|------|
| Prometheus | `/usr/local/prometheus/prometheus-3.5.1.linux-amd64/` | 解压目录，配置文件 `prometheus.yml` 和 `rules/` 都在此目录下 |
| Grafana | `/usr/share/grafana/`（RPM 安装） | 配置 `/etc/grafana/`，数据 `/var/lib/grafana/` |
| Alertmanager | `/usr/local/alertmanager/` | 解压目录 |
| node_exporter | `/usr/local/node_exporter/` | 目录，可执行文件为 `node_exporter` |
| mysqld_exporter | `/usr/local/mysqld_exporter/` | 目录，可执行文件为 `mysqld_exporter` |
| redis_exporter | `/usr/local/redis_exporter` | 已经是可执行文件 ✅ |
| TaskManager | `/home/taskmanager/` | Docker Compose 部署 |

**Docker 端口映射**（从 `docker ps` 获取）：

| 容器 | 宿主机端口 | 容器端口 | 说明 |
|------|-----------|---------|------|
| taskmanager-backend | 5000 | 5000 | 后端 API + /metrics |
| taskmanager-mysql | **3308** | 3306 | MySQL 数据库 |
| taskmanager-redis | **6380** | 6379 | Redis 缓存 |
| taskmanager-frontend | 80 | 80 | 前端 Nginx |

---

## 一、部署前检查清单

在开始之前，先确认以下组件已正常运行：

```bash
# 检查 Prometheus（手动安装，检查进程）
ps aux | grep prometheus | grep -v grep
curl -s http://localhost:9090/-/healthy

# 检查 Grafana
ps aux | grep grafana | grep -v grep
curl -s http://localhost:3000/api/health

# 检查 Alertmanager
ps aux | grep alertmanager | grep -v grep
curl -s http://localhost:9093/-/healthy

# 检查 Node Exporter（如果已运行）
curl -s http://localhost:9100/metrics | head -5

# 检查 MySQL Exporter（如果已运行）
curl -s http://localhost:9104/metrics | head -5
```

> **注意**：你的服务器上 Prometheus/Grafana/Alertmanager 是手动启动的（非 systemd），后续所有操作中的 `systemctl` 命令需要替换为直接操作进程或写成启动脚本。

---

## 二、步骤一：配置 Exporter（根据你的实际路径）

> **你的服务器现状**：
> - `node_exporter` 在 `/usr/local/node_exporter/`（目录，二进制在里面）
> - `mysqld_exporter` 在 `/usr/local/mysqld_exporter/`（目录，二进制在里面）
> - `redis_exporter` 在 `/usr/local/redis_exporter`（已经是可执行文件 ✅）

### 2.1 Node Exporter（宿主机系统指标）

你的 `node_exporter` 二进制在 `/usr/local/node_exporter/node_exporter`，直接用它起 systemd 服务：

```bash
sudo tee /etc/systemd/system/node_exporter.service << 'EOF'
[Unit]
Description=Node Exporter
After=network.target

[Service]
Type=simple
User=nobody
ExecStart=/usr/local/node_exporter/node_exporter \
  --collector.filesystem.mount-points-exclude='^/(sys|proc|dev|host|etc)($$|/)' \
  --collector.diskstats.ignored-devices='^(ram|loop|fd|sr|nbd)\d+$$'

[Install]
WantedBy=multi-user.target
EOF

sudo systemctl daemon-reload
sudo systemctl enable --now node_exporter
sudo systemctl status node_exporter

# 验证
curl -s http://localhost:9100/metrics | head -20
```

### 2.2 MySQL Exporter（数据库指标）

你的 `mysqld_exporter` 二进制在 `/usr/local/mysqld_exporter/mysqld_exporter`。

但是关键问题：**你的 MySQL 在 Docker 容器里，端口映射是 `3308->3306`**（宿主机 3308 映射到容器 3306）。

所以 mysqld_exporter 连接时需要用 `host=localhost, port=3308`。

```bash
# 1. 创建 MySQL 监控用户（进容器执行）
docker exec -it taskmanager-mysql mysql -u root -p -e "
CREATE USER IF NOT EXISTS 'exporter'@'%' IDENTIFIED BY 'ExporterPass2026';
GRANT PROCESS, REPLICATION CLIENT, SELECT ON *.* TO 'exporter'@'%';
FLUSH PRIVILEGES;
"

# 2. 创建连接配置（注意端口是 3308，不是 3306）
sudo tee /etc/.mysqld_exporter.cnf << 'EOF'
[client]
user=exporter
password=ExporterPass2026
host=localhost
port=3308
EOF
sudo chmod 600 /etc/.mysqld_exporter.cnf

# 3. 创建 systemd 服务（注意 ExecStart 路径）
sudo tee /etc/systemd/system/mysqld_exporter.service << 'EOF'
[Unit]
Description=MySQL Exporter
After=network.target

[Service]
Type=simple
User=nobody
ExecStart=/usr/local/mysqld_exporter/mysqld_exporter \
  --config.my-cnf=/etc/.mysqld_exporter.cnf \
  --collect.info_schema.tables \
  --collect.info_schema.innodb_metrics \
  --collect.global_status \
  --collect.global_variables \
  --collect.slave_status \
  --collect.engine_innodb_status

[Install]
WantedBy=multi-user.target
EOF

sudo systemctl daemon-reload
sudo systemctl enable --now mysqld_exporter

# 4. 验证
curl -s http://localhost:9104/metrics | grep mysql_global_status_threads_connected
```

### 2.3 Redis Exporter（缓存指标）

你的 `redis_exporter` 已经是可执行文件 `/usr/local/redis_exporter`，直接使用：

**注意**：你的 Redis 端口映射是 `6380->6379`（宿主机 6380 映射到容器 6379），所以连接地址要用 `localhost:6380`。

```bash
# 创建 systemd 服务
# 注意：端口是 6380，密码从 docker-compose.yml 获取
sudo tee /etc/systemd/system/redis_exporter.service << 'EOF'
[Unit]
Description=Redis Exporter
After=network.target

[Service]
Type=simple
User=nobody
ExecStart=/usr/local/redis_exporter \
  -redis.addr redis://localhost:6380 \
  -redis.password redis_password_change_me

[Install]
WantedBy=multi-user.target
EOF

sudo systemctl daemon-reload
sudo systemctl enable --now redis_exporter

# 验证
curl -s http://localhost:9121/metrics | grep redis_up
```

> **注意**：Redis 端口映射是 `6380->6379`，MySQL 端口映射是 `3308->3306`，配置中已使用正确的宿主机端口。

---

## 三、步骤二：配置 TaskManager 后端暴露 Metrics

你的项目是 Docker 部署的，`prometheus-flask-exporter` 依赖已经添加到了 `backend/requirements.txt` 中。

> **重要**：由于 Gunicorn 使用多 worker 模式，`prometheus-flask-exporter` 需要使用多进程版本。代码已更新为 `GunicornInternalPrometheusMetrics`，你需要重新上传 `backend/app/metrics.py` 后重建镜像。

```bash
cd /home/taskmanager

# 1. 先上传更新后的 metrics.py（从本地上传）
# scp backend/app/metrics.py root@服务器IP:/home/taskmanager/backend/app/metrics.py

# 2. 重新构建后端镜像
docker compose build backend

# 3. 重启后端容器
docker compose up -d backend

# 4. 等几秒后验证 /metrics 端点
sleep 5
curl -s http://localhost:5000/metrics | head -30
```

你应该看到类似以下的输出：
```
# HELP flask_http_request_total Total number of HTTP requests
# TYPE flask_http_request_total counter
flask_http_request_total{method="GET",status="200"} 45.0
# HELP flask_http_request_duration_seconds HTTP request duration
# TYPE flask_http_request_duration_seconds histogram
...
```

> **注意**：后端容器的 5000 端口已映射到宿主机（`0.0.0.0:5000->5000/tcp`），Prometheus 可以直接通过 `localhost:5000` 采集指标。

---

## 四、步骤三：配置 Prometheus

你的 Prometheus 安装在 `/usr/local/prometheus/prometheus-3.5.1.linux-amd64/`。

### 4.1 放置告警规则文件

```bash
# 你已有 rules 目录，直接复制进去
PROM_DIR=/usr/local/prometheus/prometheus-3.5.1.linux-amd64

sudo cp /home/taskmanager/monitoring/prometheus/alert_rules.yml \
    $PROM_DIR/rules/taskmanager_alerts.yml
```

### 4.2 更新 Prometheus 主配置

编辑 `$PROM_DIR/prometheus.yml`，确保 `rule_files` 包含告警规则，并在 `scrape_configs` 下**追加**以下内容：

```bash
PROM_DIR=/usr/local/prometheus/prometheus-3.5.1.linux-amd64

# 先检查 rule_files 是否已配置
grep -n "rule_files" $PROM_DIR/prometheus.yml

# 如果 rule_files 不存在，添加
# 如果已存在，追加 taskmanager_alerts.yml 到 rule_files 列表

# 追加 scrape job（不要覆盖已有配置）
sudo tee -a $PROM_DIR/prometheus.yml << 'EOF'

# =============================================
# TaskManager 项目监控配置
# =============================================

# 1. TaskManager Flask 后端
- job_name: 'taskmanager-backend'
  metrics_path: '/metrics'
  scrape_interval: 15s
  static_configs:
    - targets: ['localhost:5000']
      labels:
        service: 'backend'
        app: 'taskmanager'

# 2. MySQL 数据库
- job_name: 'taskmanager-mysql'
  scrape_interval: 15s
  static_configs:
    - targets: ['localhost:9104']
      labels:
        service: 'mysql'
        app: 'taskmanager'

# 3. Redis 缓存
- job_name: 'taskmanager-redis'
  scrape_interval: 15s
  static_configs:
    - targets: ['localhost:9121']
      labels:
        service: 'redis'
        app: 'taskmanager'

# 4. 宿主机系统
- job_name: 'node'
  scrape_interval: 15s
  static_configs:
    - targets: ['localhost:9100']
      labels:
        service: 'host'
        app: 'taskmanager'
EOF
```

同时确保 `rule_files` 中包含告警规则路径。编辑 `$PROM_DIR/prometheus.yml`，找到 `rule_files` 部分，确保有：

```yaml
rule_files:
  - 'rules/taskmanager_alerts.yml'
```

### 4.3 验证配置并重载

```bash
PROM_DIR=/usr/local/prometheus/prometheus-3.5.1.linux-amd64

# 检查配置语法
$PROM_DIR/promtool check config $PROM_DIR/prometheus.yml

# 重载配置（热加载，无需重启）
curl -X POST http://localhost:9090/-/reload

# 如果热加载失败，手动重启 Prometheus
# 先找到进程并杀掉
ps aux | grep prometheus | grep -v grep
# kill -HUP <PID>  # 或 kill <PID> 后重新启动

# 查看 Targets 状态
curl -s http://localhost:9090/api/v1/targets | python3 -m json.tool | grep -E '"job"|"health"'
```

预期结果：所有 4 个 target 状态为 `"health": "up"`。

---

## 五、步骤四：配置 Alertmanager 告警通知

你的 Alertmanager 在 `/usr/local/alertmanager/`。

### 5.1 编辑 Alertmanager 配置

将 [monitoring/alertmanager/alertmanager.yml](file:///f:/work_zt/trae_project/taskmanager/monitoring/alertmanager/alertmanager.yml) 复制到服务器：

```bash
ALERT_DIR=/usr/local/alertmanager

sudo cp /home/taskmanager/monitoring/alertmanager/alertmanager.yml \
    $ALERT_DIR/alertmanager.yml
```

### 5.2 修改通知配置（关键步骤）

编辑 `/usr/local/alertmanager/alertmanager.yml`，修改以下内容为你自己的信息：

**方式一：邮件通知（推荐配置）**

```yaml
global:
  smtp_smarthost: 'smtp.qq.com:587'          # QQ邮箱SMTP
  smtp_from: '你的邮箱@qq.com'
  smtp_auth_username: '你的邮箱@qq.com'
  smtp_auth_password: '你的QQ邮箱授权码'       # 不是QQ密码，是SMTP授权码
  smtp_require_tls: true
```

> **QQ邮箱授权码获取**：QQ邮箱 → 设置 → 账户 → POP3/IMAP/SMTP服务 → 开启 → 生成授权码
>
> **163邮箱**：smtp.163.com:465
>
> **企业微信邮箱**：smtp.exmail.qq.com:587

**方式二：企业微信机器人通知**

1. 在企业微信群中添加机器人，获取 Webhook URL
2. 修改 `receivers` 部分：

```yaml
receivers:
  - name: 'critical-receiver'
    webhook_configs:
      - url: 'https://qyapi.weixin.qq.com/cgi-bin/webhook/send?key=你的机器人KEY'
        send_resolved: true
```

**方式三：钉钉机器人通知**

钉钉需要中转服务，推荐使用 `prometheus-webhook-dingtalk`：

```bash
# 下载并启动 dingtalk webhook 中转
cd /usr/local
wget https://github.com/timonwong/prometheus-webhook-dingtalk/releases/download/v2.1.0/prometheus-webhook-dingtalk-2.1.0.linux-amd64.tar.gz
tar xzf prometheus-webhook-dingtalk-2.1.0.linux-amd64.tar.gz

# 配置钉钉 webhook
cat > prometheus-webhook-dingtalk-2.1.0.linux-amd64/config.yml << 'EOF'
targets:
  webhook1:
    url: https://oapi.dingtalk.com/robot/send?access_token=你的钉钉TOKEN
    secret: 你的加签密钥
EOF

# 启动中转服务（默认端口 8060）
./prometheus-webhook-dingtalk-2.1.0.linux-amd64/prometheus-webhook-dingtalk &
```

然后在 Alertmanager 中配置：
```yaml
receivers:
  - name: 'critical-receiver'
    webhook_configs:
      - url: 'http://localhost:8060/dingtalk/webhook1/send'
        send_resolved: true
```

### 5.3 复制通知模板

```bash
ALERT_DIR=/usr/local/alertmanager

sudo mkdir -p $ALERT_DIR/templates
sudo cp /home/taskmanager/monitoring/alertmanager/templates/default.tmpl \
    $ALERT_DIR/templates/
```

### 5.4 重启 Alertmanager

```bash
# 手动重启 Alertmanager（非 systemd）
# 先找到进程
ps aux | grep alertmanager | grep -v grep

# 杀掉旧进程
kill $(pgrep alertmanager)

# 重新启动（根据你的实际启动命令调整）
cd /usr/local/alertmanager
nohup ./alertmanager --config.file=alertmanager.yml --storage.path=data/ > alertmanager.log 2>&1 &

# 验证
curl -s http://localhost:9093/api/v2/status | python3 -m json.tool
```

---

## 六、步骤五：导入 Grafana 仪表盘

### 6.1 通过 Web 界面导入（推荐）

1. 浏览器访问：`http://服务器IP:3000`
2. 登录（默认 admin/admin）
3. 左侧菜单 → **Dashboards** → **New** → **Import**
4. 点击 **Upload JSON file**，选择 `monitoring/grafana/dashboards/taskmanager-overview.json`
5. 在 **Prometheus** 下拉框中选择你已有的 Prometheus 数据源
6. 点击 **Import**

### 6.2 通过 API 导入（命令行方式）

```bash
# 导入仪表盘
curl -X POST http://localhost:3000/api/dashboards/db \
  -u admin:<YOUR_GRAFANA_PASSWORD> \
  -H "Content-Type: application/json" \
  -d @/home/taskmanager/monitoring/grafana/dashboards/taskmanager-overview.json
```

### 6.3 仪表盘面板说明

| 面板组 | 面板名称 | 看什么 |
|--------|---------|--------|
| **服务概览** | 4个状态卡 | 后端/MySQL/Redis/宿主机是否在线 |
| **系统资源** | CPU 使用率 | 特别注意 I/O Wait 线（红色），上次事故就是 wa 飙到 95% |
| **系统资源** | 内存使用 | 关注 Used 是否逼近 Total |
| **系统资源** | 磁盘使用率 | 磁盘满之前会收到告警 |
| **系统资源** | 系统负载 | 1m/5m/15m 负载趋势 |
| **应用性能** | API 请求速率 | 按状态码区分，绿色=正常，红色=500错误 |
| **应用性能** | 响应时间 P50/P95/P99 | P95>2秒触发告警 |
| **应用性能** | 错误率 | 5xx 占比超过 5% 触发告警 |
| **应用性能** | 端点请求量 Top10 | 哪些 API 被调用最多 |
| **数据库监控** | MySQL 连接数 | 连接数>40 触发告警 |
| **数据库监控** | 查询速率 QPS | 慢查询增多触发告警 |
| **数据库监控** | InnoDB Buffer Pool | 缓冲池使用情况 |
| **Redis 监控** | 内存使用率 | >80% 触发告警 |
| **Redis 监控** | 连接数/阻塞客户端 | 是否有阻塞 |
| **Redis 监控** | 命令速率/命中率 | 缓存命中率趋势 |

---

## 七、步骤六：告警规则说明

### 7.1 告警级别定义

| 级别 | 含义 | 通知方式 | 响应要求 |
|------|------|---------|---------|
| **critical** 🔴 | 服务中断或即将中断 | 邮件 + Webhook | 5分钟内响应 |
| **warning** 🟡 | 指标异常，需要关注 | 邮件 + Webhook | 30分钟内查看 |
| **info** 🔵 | 信息通知 | 仅 Webhook | 无需立即处理 |

### 7.2 全部告警规则一览

| 告警名称 | 触发条件 | 级别 | 场景 |
|---------|---------|------|------|
| **ServiceDown** | 服务不可达 > 1分钟 | critical | 后端/MySQL/Redis挂了 |
| **HighMemoryUsage** | 内存 > 90% | critical | 上次事故就是内存耗尽 |
| **HighCPUWait** | I/O Wait > 30% | critical | 磁盘严重阻塞，你上次遇到的 wa=95% |
| **DiskFull** | 磁盘 > 90% | critical | 磁盘满了写不进去 |
| **HighMemoryUsage** | 内存 > 80% | warning | 提前预警 |
| **HighCPUUsage** | CPU > 80% | warning | CPU使用偏高 |
| **HighErrorRate** | 5xx错误 > 5% | warning | 后端代码有问题 |
| **SlowResponseTime** | P95响应 > 2秒 | warning | 性能瓶颈 |
| **HighDatabaseConnections** | MySQL连接 > 40 | warning | 连接池可能不够 |
| **MySQLSlowQueries** | 慢查询 > 1/min | warning | SQL需要优化 |
| **HighRedisMemoryUsage** | Redis > 80% | warning | 缓存要满了 |
| **DiskUsageTrend** | 24小时将满 | warning | 磁盘趋势预测 |
| **BackendRestart** | 10分钟内重启 | info | 记录重启事件 |

### 7.3 告警抑制机制

告警抑制的作用是**避免告警风暴**。当系统出现严重故障时，只发最关键的告警：

```
场景 1：内存 91%（critical）
  → 触发 critical 级别 HighMemoryUsage
  → 同名的 warning 级别 HighMemoryUsage 被抑制
  → 结果：你只收到 1 条 critical 告警，而不是 2 条

场景 2：后端服务挂了
  → 触发 ServiceDown (critical)
  → HighErrorRate 和 SlowResponseTime 被抑制
  → 结果：你收到 "服务挂了"，而不是 "服务挂了" + "错误率高" + "响应慢" 三条
```

### 7.4 告警分组机制

同一时间段内，相同类型的告警会被合并发送：

- **critical 级别**：按告警名+实例分组，5秒内到达的告警合并为一条，每15秒发送一次
- **warning 级别**：按告警名分组，30秒内合并，每1分钟发送一次
- **info 级别**：5分钟内合并，每12小时最多通知一次

```
示例：MySQL 连接数告警
  14:30:00 连接数=41 → 触发告警
  14:30:03 连接数=43 → 10秒内，与上一条合并
  14:30:10 连接数=45 → 15秒后，发送合并后的通知："MySQL连接数持续偏高，当前45"
```

---

## 八、步骤七：验证整个监控链路

### 8.1 端到端验证

```bash
# 1. 确认所有 Exporter 正常运行
curl -s http://localhost:9100/metrics | head -1   # Node Exporter
curl -s http://localhost:9104/metrics | head -1   # MySQL Exporter
curl -s http://localhost:9121/metrics | head -1   # Redis Exporter
curl -s http://localhost:5000/metrics | head -1   # Flask 后端

# 2. 确认 Prometheus 采集到了数据
# 检查后端指标
curl -s 'http://localhost:9090/api/v1/query?query=up{job="taskmanager-backend"}' | python3 -m json.tool
# 检查系统指标
curl -s 'http://localhost:9090/api/v1/query?query=node_memory_MemTotal_bytes' | python3 -m json.tool

# 3. 确认告警规则已加载
curl -s 'http://localhost:9090/api/v1/rules' | python3 -m json.tool | grep -E 'alert|name'

# 4. 确认 Alertmanager 正常
curl -s http://localhost:9093/api/v2/status | python3 -m json.tool

# 5. 确认 Grafana 数据源正常
curl -s -u admin:admin 'http://localhost:3000/api/datasources' | python3 -m json.tool
```

### 8.2 手动触发测试告警

```bash
# 临时降低阈值以触发告警
# 在 Prometheus 中查询：ALERTS{alertname="HighMemoryUsage"}
# 如果内存使用率 > 80%，应该能在 Alerts 页面看到 pending 或 firing 状态

# 在 Prometheus 的 /alerts 页面查看：
# http://服务器IP:9090/alerts
```

### 8.3 模拟告警通知测试

```bash
# 使用 Alertmanager 的测试接口
curl -X POST http://localhost:9093/api/v2/alerts \
  -H "Content-Type: application/json" \
  -d '[{
    "labels": {
      "alertname": "TestAlert",
      "severity": "warning",
      "service": "test",
      "instance": "localhost"
    },
    "annotations": {
      "summary": "这是一条测试告警",
      "description": "如果你收到这条消息，说明通知通道配置正确"
    },
    "startsAt": "'$(date -u +%Y-%m-%dT%H:%M:%SZ)'",
    "endsAt": "'$(date -u -d '+1 hour' +%Y-%m-%dT%H:%M:%SZ)'"
  }]'
```

---

## 九、日常运维操作

### 9.1 查看当前告警

```bash
# 在 Prometheus 中查看
curl -s 'http://localhost:9090/api/v1/alerts' | python3 -m json.tool | grep -A5 '"state":"firing"'

# 在 Alertmanager 中查看
curl -s 'http://localhost:9093/api/v2/alerts' | python3 -m json.tool
```

### 9.2 临时静默告警

在计划维护期间，可以临时静默告警：

```bash
# 通过 Alertmanager API 创建静默（静默 2 小时）
curl -X POST http://localhost:9093/api/v2/silences \
  -H "Content-Type: application/json" \
  -d '{
    "matchers": [
      {"name": "alertname", "value": "ServiceDown", "isRegex": false}
    ],
    "startsAt": "'$(date -u +%Y-%m-%dT%H:%M:%SZ)'",
    "endsAt": "'$(date -u -d '+2 hours' +%Y-%m-%dT%H:%M:%SZ)'",
    "createdBy": "运维人员",
    "comment": "计划维护窗口"
  }'
```

也可以在 Prometheus 的 Web UI 中操作：`http://服务器IP:9090/silences`

### 9.3 修改告警规则

```bash
PROM_DIR=/usr/local/prometheus/prometheus-3.5.1.linux-amd64

# 编辑告警规则
sudo vim $PROM_DIR/rules/taskmanager_alerts.yml

# 验证规则语法
$PROM_DIR/promtool check rules $PROM_DIR/rules/taskmanager_alerts.yml

# 热加载
curl -X POST http://localhost:9090/-/reload
```

### 9.4 查看 Prometheus 存储状态

```bash
# 查看存储使用情况
curl -s 'http://localhost:9090/api/v1/status/tsdb' | python3 -m json.tool

# 输出示例：
# "numSeries": 1234          # 当前时间序列数
# "headStats": {
#   "numSeries": 1234
# }
```

### 9.5 数据备份

```bash
# 手动备份
bash /home/taskmanager/monitoring/backup.sh

# 设置定时备份（每天凌晨 2 点）
crontab -e
# 添加：
0 2 * * * /home/taskmanager/monitoring/backup.sh >> /var/log/taskmanager-backup.log 2>&1
```

备份内容：
- Prometheus 配置文件与告警规则
- Prometheus 时序数据快照
- Grafana 配置文件与 SQLite 数据库
- Grafana 仪表盘 JSON 导出
- Alertmanager 配置文件与模板

---

## 十、配置企业微信/钉钉通知（详细步骤）

### 10.1 企业微信机器人

```
步骤：
1. 打开企业微信 → 找到目标群聊
2. 群设置 → 群机器人 → 添加机器人 → 新创建一个
3. 复制 Webhook 地址，格式类似：
   https://qyapi.weixin.qq.com/cgi-bin/webhook/send?key=xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx
4. 将地址填入 alertmanager.yml 的 webhook URL
5. 重启 Alertmanager
```

### 10.2 钉钉机器人

钉钉的安全机制要求加签或关键词匹配，推荐使用 `prometheus-webhook-dingtalk` 中转：

```bash
# 1. 下载中转服务
cd /usr/local
wget https://github.com/timonwong/prometheus-webhook-dingtalk/releases/download/v2.1.0/prometheus-webhook-dingtalk-2.1.0.linux-amd64.tar.gz
tar xzf prometheus-webhook-dingtalk-2.1.0.linux-amd64.tar.gz
cd prometheus-webhook-dingtalk-2.1.0.linux-amd64

# 2. 配置
cat > config.yml << 'EOF'
targets:
  taskmanager:
    url: https://oapi.dingtalk.com/robot/send?access_token=你的TOKEN
    secret: SEC你的加签密钥
EOF

# 3. 创建 systemd 服务
sudo tee /etc/systemd/system/prometheus-webhook-dingtalk.service << 'EOF'
[Unit]
Description=Prometheus Webhook Dingtalk
After=network.target

[Service]
Type=simple
ExecStart=/usr/local/prometheus-webhook-dingtalk-2.1.0.linux-amd64/prometheus-webhook-dingtalk --config.file=/usr/local/prometheus-webhook-dingtalk-2.1.0.linux-amd64/config.yml
Restart=always

[Install]
WantedBy=multi-user.target
EOF

sudo systemctl daemon-reload
sudo systemctl enable --now prometheus-webhook-dingtalk

# 4. 在 alertmanager.yml 中配置 webhook URL
# url: 'http://localhost:8060/dingtalk/taskmanager/send'
```

---

## 十一、故障排查指南

### 问题 1：Prometheus Target 显示 DOWN

```bash
# 检查具体哪个 target 挂了
curl -s 'http://localhost:9090/api/v1/targets' | python3 -m json.tool | grep -B5 '"health":"down"'

# 常见原因及解决：
# 1. 服务未启动 → systemctl start <服务名>
# 2. 端口冲突 → netstat -tlnp | grep <端口号>
# 3. 防火墙拦截 → firewall-cmd --add-port=<端口>/tcp
```

### 问题 2：Grafana 仪表盘无数据

```bash
# 1. 检查数据源连接
curl -s -u admin:admin 'http://localhost:3000/api/datasources/proxy/1/api/v1/status/config' | python3 -m json.tool

# 2. 检查时间范围：仪表盘右上角的时间选择器是否覆盖了数据存在的时段
# 3. 检查 Prometheus 中是否有数据
curl -s 'http://localhost:9090/api/v1/query?query=up' | python3 -m json.tool
```

### 问题 3：告警不发送

```bash
# 1. 检查告警是否触发
curl -s 'http://localhost:9090/api/v1/alerts' | python3 -m json.tool | grep -E '"state"|"alertname"'

# 2. 检查 Alertmanager 是否收到告警
curl -s 'http://localhost:9093/api/v2/alerts' | python3 -m json.tool

# 3. 检查 Alertmanager 日志
tail -f /usr/local/alertmanager/alertmanager.log

# 4. 检查 SMTP 连通性
telnet smtp.qq.com 587
```

### 问题 4：Prometheus 占用内存过高

```bash
# 查看当前内存
ps aux | grep prometheus

# 解决方案：
# 1. 减少数据保留时间（编辑启动命令或启动脚本）
#    启动参数添加：--storage.tsdb.retention.time=7d
# 2. 限制存储大小：--storage.tsdb.retention.size=1GB
```

### 问题 5：MySQL Exporter 报 Permission Denied

```bash
# 确认监控用户权限（进容器执行）
docker exec -it taskmanager-mysql mysql -u root -p -e "SHOW GRANTS FOR 'exporter'@'%';"

# 需要以下权限：
# GRANT PROCESS, REPLICATION CLIENT, SELECT ON *.* TO 'exporter'@'%';
```

---

## 十二、配置文件汇总

| 文件 | 服务器路径 | 用途 |
|------|-----------|------|
| prometheus.yml | `/usr/local/prometheus/prometheus-3.5.1.linux-amd64/prometheus.yml` | Prometheus 主配置 |
| taskmanager_alerts.yml | `/usr/local/prometheus/prometheus-3.5.1.linux-amd64/rules/taskmanager_alerts.yml` | 告警规则 |
| alertmanager.yml | `/usr/local/alertmanager/alertmanager.yml` | 告警管理与通知 |
| default.tmpl | `/usr/local/alertmanager/templates/default.tmpl` | 通知模板 |
| taskmanager-overview.json | Grafana 中导入 | 监控仪表盘 |
| backup.sh | `/home/taskmanager/monitoring/backup.sh` | 数据备份脚本 |

---

## 十三、关键指标速查

| 指标 | PromQL 查询 | 正常范围 |
|------|-----------|---------|
| 后端存活 | `up{job="taskmanager-backend"}` | 1 |
| CPU 使用率 | `100 - (avg(rate(node_cpu_seconds_total{mode="idle"}[1m])) * 100)` | < 80% |
| 内存使用率 | `(1 - node_memory_MemAvailable_bytes/node_memory_MemTotal_bytes) * 100` | < 80% |
| I/O Wait | `rate(node_cpu_seconds_total{mode="iowait"}[5m]) * 100` | < 10% |
| 磁盘使用率 | `(1 - node_filesystem_avail_bytes{mountpoint="/"}/node_filesystem_size_bytes{mountpoint="/"}) * 100` | < 85% |
| API 5xx 错误率 | `sum(rate(flask_http_request_total{status=~"5.."}[5m])) / sum(rate(flask_http_request_total[5m])) * 100` | < 1% |
| P95 响应时间 | `histogram_quantile(0.95, sum(rate(flask_http_request_duration_seconds_bucket[5m])) by (le))` | < 1s |
| MySQL 连接数 | `mysql_global_status_threads_connected` | < 40 |
| MySQL 慢查询 | `rate(mysql_global_status_slow_queries[5m])` | < 0.1 |
| Redis 命中率 | `rate(redis_keyspace_hits_total[5m]) / (rate(redis_keyspace_hits_total[5m]) + rate(redis_keyspace_misses_total[5m]))` | > 90% |

---

*文档版本：v2.0 | 适配本地部署 | 最后更新：2026-06-02*