# TaskManager 监控告警系统前端操作手册

## 一、系统访问地址

| 服务 | 地址 | 账号密码 |
|------|------|----------|
| Grafana | http://8.140.237.169:3000 | admin / =Nf$VE;_!m^{oDgE |
| Prometheus | http://8.140.237.169:9090 | 无需认证 |
| Alertmanager | http://8.140.237.169:9093 | 无需认证 |

---

## 二、Grafana 操作（http://8.140.237.169:3000）

### 2.1 登录

1. 浏览器打开 http://8.140.237.169:3000
2. 输入用户名 `admin`，密码 `=Nf$VE;_!m^{oDgE`
3. 点击 **Log In**

### 2.2 查看仪表盘

1. 左侧菜单点击 **Dashboards**（四格图标）
2. 找到 **TaskManager Overview** 仪表盘，点击进入
3. 仪表盘包含以下面板：

| 面板 | 说明 | 关注指标 |
|------|------|----------|
| CPU 使用率 | 服务器 CPU 占用 | >80% 需关注 |
| 内存使用率 | 服务器内存占用 | >85% 需关注 |
| 磁盘使用率 | 根分区磁盘占用 | >90% 需清理 |
| 磁盘 I/O 等待 | CPU 等待磁盘时间 | >30% 系统会卡 |
| 网络流量 | 入站/出站流量 | 异常突增需排查 |
| HTTP 请求总数 | 后端 API 请求量 | 观察趋势 |
| HTTP 请求延迟 | API 响应时间 P95 | >2s 需优化 |
| HTTP 错误率 | 5xx 错误占比 | >5% 需排查 |
| MySQL 连接数 | 当前数据库连接 | 接近30需关注 |
| MySQL 慢查询 | 慢查询数量 | 增多需优化SQL |
| Redis 内存 | 缓存内存占用 | >80% 需关注 |

4. 右上角可调整时间范围：**Last 5 minutes / Last 1 hour / Last 24 hours**
5. 点击 **Refresh** 按钮手动刷新，或设置自动刷新间隔（推荐 30s）

### 2.3 创建新仪表盘

1. 左侧菜单 **Dashboards** → **New Dashboard**
2. 选择 **Add visualization**
3. 选择数据源 **prometheus**
4. 在 Query 框输入 PromQL 表达式，常用查询：

```
# CPU 使用率
100 - (avg(rate(node_cpu_seconds_total{mode="idle"}[5m])) * 100)

# 内存使用率
(1 - node_memory_MemAvailable_bytes / node_memory_MemTotal_bytes) * 100

# 磁盘使用率
(1 - node_filesystem_avail_bytes{mountpoint="/"} / node_filesystem_size_bytes{mountpoint="/"}) * 100

# 后端请求延迟 P95
histogram_quantile(0.95, sum(rate(flask_http_request_duration_seconds_bucket[5m])) by (le))

# MySQL 活跃连接数
mysql_global_status_threads_connected

# Redis 内存使用
redis_memory_used_bytes
```

5. 右侧设置面板名称、单位（percent / bytes / seconds）
6. 点击 **Save** 保存仪表盘

### 2.4 设置告警通知渠道

1. 左侧菜单 **Alerting** → **Contact points**
2. 点击 **Add contact point**
3. 常用渠道配置：

**邮件通知：**
- Name: `email-notify`
- Type: `Email`
- Address: `你的邮箱@163.com`

**钉钉机器人：**
- Name: `dingtalk`
- Type: `Webhook`
- URL: `https://oapi.dingtalk.com/robot/send?access_token=你的token`
- HTTP Method: `POST`

**企业微信机器人：**
- Name: `wechat`
- Type: `Webhook`
- URL: `https://qyapi.weixin.qq.com/cgi-bin/webhook/send?key=你的key`
- HTTP Method: `POST`

4. 点击 **Test** 测试通知是否送达
5. 点击 **Save**

### 2.5 创建 Grafana 告警规则

1. 左侧菜单 **Alerting** → **Alert rules**
2. 点击 **New alert rule**
3. 填写规则：

| 字段 | 示例值 |
|------|--------|
| Rule name | 内存使用率过高 |
| Query | `(1 - node_memory_MemAvailable_bytes / node_memory_MemTotal_bytes) * 100` |
| Threshold | IS ABOVE 85 |
| Evaluate every | 30s |
| For | 2m |
| Contact point | 选择上面创建的通知渠道 |

4. 点击 **Save rule**

### 2.6 查看告警历史

1. 左侧菜单 **Alerting** → **Alert rules** → 查看各规则状态
2. 已触发的告警会显示红色/橙色
3. 也可在 **Alerting** → **Notifications** 查看通知发送记录

---

## 三、Prometheus 操作（http://8.140.237.169:9090）

### 3.1 查询数据（PromQL）

1. 打开 http://8.140.237.169:9090
2. 默认进入 **Graph** 页面
3. 在查询框输入 PromQL，点击 **Execute**

**常用查询语句：**

```
# === 系统资源 ===

# 所有监控目标是否在线（1=在线，0=离线）
up

# CPU 使用率（百分比）
100 - (avg(rate(node_cpu_seconds_total{mode="idle"}[5m])) * 100)

# 内存使用率（百分比）
(1 - node_memory_MemAvailable_bytes / node_memory_MemTotal_bytes) * 100

# 磁盘使用率（百分比）
(1 - node_filesystem_avail_bytes{mountpoint="/"} / node_filesystem_size_bytes{mountpoint="/"}) * 100

# 磁盘 I/O 等待（百分比，>30% 系统会卡）
rate(node_cpu_seconds_total{mode="iowait"}[5m]) * 100

# 可用内存（MB）
node_memory_MemAvailable_bytes / 1024 / 1024

# === 应用指标 ===

# 后端 HTTP 请求总数
flask_http_request_total

# 后端每秒请求数（QPS）
sum(rate(flask_http_request_total[5m]))

# 后端 5xx 错误率
sum(rate(flask_http_request_total{status=~"5.."}[5m])) / sum(rate(flask_http_request_total[5m])) * 100

# 后端 P95 响应延迟（秒）
histogram_quantile(0.95, sum(rate(flask_http_request_duration_seconds_bucket[5m])) by (le))

# 各接口请求量排行
topk(10, sum(flask_http_request_total) by (endpoint))

# === 数据库指标 ===

# MySQL 当前连接数
mysql_global_status_threads_connected

# MySQL 每秒查询数
rate(mysql_global_status_queries[5m])

# MySQL 慢查询增长速率
rate(mysql_global_status_slow_queries[5m])

# === 缓存指标 ===

# Redis 内存使用（MB）
redis_memory_used_bytes / 1024 / 1024

# Redis 连接数
redis_connected_clients

# Redis 命中率
rate(redis_keyspace_hits_total[5m]) / (rate(redis_keyspace_hits_total[5m]) + rate(redis_keyspace_misses_total[5m])) * 100
```

### 3.2 切换图表类型

- **Console**：表格形式展示当前值
- **Graph**：折线图展示趋势（推荐）
- 点击 **Graph** 标签后可调整时间范围和刷新间隔

### 3.3 检查监控目标状态

1. 顶部菜单 **Status** → **Targets**
2. 查看所有采集目标：

| Job | 预期状态 | 说明 |
|-----|---------|------|
| taskmanager-backend | UP | 后端 /metrics |
| taskmanager-mysql | UP | MySQL Exporter |
| taskmanager-redis | UP | Redis Exporter |
| node | UP | Node Exporter |
| prometheus | UP | Prometheus 自身 |

3. 如果状态为 **DOWN**，点击目标查看错误原因

### 3.4 查看告警规则状态

1. 顶部菜单 **Alerts** → 查看所有规则
4. 状态含义：
   - **INACTIVE**（绿色）：正常，未触发
   - **PENDING**（黄色）：刚触发，等待 for 持续时间
   - **FIRING**（红色）：已触发，正在告警

### 3.5 查询配置和运行状态

1. **Status** → **Configuration**：查看当前 prometheus.yml 配置
2. **Status** → **Flags**：查看启动参数
3. **Status** → **TSDB Status**：查看时序数据库状态和数据量
4. **Status** → **Runtime & Build Information**：版本信息

---

## 四、Alertmanager 操作（http://8.140.237.169:9093）

### 4.1 查看当前告警

1. 打开 http://8.140.237.169:9093
2. 默认显示当前活跃的告警列表
3. 每条告警显示：
   - **告警名称**（Alertname）
   - **严重级别**（Severity）
   - **状态**（Firing / Resolved）
   - **开始时间**
   - **描述信息**

### 4.2 告警静默（Silences）

当某个告警已知且正在处理时，可以静默避免重复通知：

1. 左侧菜单 **Silences**
2. 点击 **New Silence**
3. 填写：
   - **Matchers**: `alertname=HighMemoryUsage`（匹配要静默的告警）
   - **Duration**: `2h`（静默时长）
   - **Comment**: `正在扩容内存，预计2小时完成`
4. 点击 **Create**
5. 静默期间该告警不会发送通知

### 4.3 查看告警状态

1. 左侧菜单 **Status** → 查看当前配置和集群状态
2. 可看到：
   - 当前加载的配置文件
   - 接收器（Receivers）列表
   - 抑制规则（Inhibit Rules）

### 4.4 发送测试告警

在服务器命令行执行：

```bash
curl -XPOST http://localhost:9093/api/v2/alerts -H "Content-Type: application/json" -d '[
  {
    "labels": {
      "alertname": "TestAlert",
      "severity": "warning",
      "instance": "localhost"
    },
    "annotations": {
      "summary": "测试告警",
      "description": "这是一条测试告警"
    },
    "startsAt": "'$(date -u +%Y-%m-%dT%H:%M:%S.000Z)'"
  }
]'
```

然后在 Alertmanager 页面和邮箱中确认是否收到。

---

## 五、日常巡检流程

### 5.1 每日巡检（5分钟）

1. **打开 Grafana** → TaskManager 仪表盘
   - 检查 CPU、内存、磁盘是否正常
   - 检查 HTTP 错误率是否为 0
   - 检查 MySQL 连接数是否正常（<20）

2. **打开 Prometheus** → Status → Targets
   - 确认所有目标都是 UP

3. **打开 Alertmanager**
   - 确认无异常告警

### 5.2 周度巡检（15分钟）

1. **Grafana** 查看一周趋势
   - 内存使用趋势是否持续上升
   - 磁盘增长速度
   - 请求量变化

2. **Prometheus** 执行查询
   ```
   # 磁盘增长趋势
   predict_linear(node_filesystem_avail_bytes{mountpoint="/"}[7d], 7*24*3600)

   # 一周平均 CPU
   avg_over_time((100 - avg(rate(node_cpu_seconds_total{mode="idle"}[5m])) * 100)[7d])
   ```

3. 检查是否有积压的静默规则需要清理

### 5.3 告警响应流程

```
收到告警邮件
    │
    ▼
登录 Grafana 查看仪表盘 ──→ 确认是否误报
    │                           │
    │ 是误报                    │ 确认故障
    ▼                           ▼
调整告警阈值                登录服务器排查
    │                           │
    ▼                           ▼
在 Alertmanager 静默    定位原因并修复
    │                           │
    ▼                           ▼
记录到运维日志            确认告警恢复
                                │
                                ▼
                           编写故障报告
```

---

## 六、常见操作速查

### 6.1 临时关闭某条告警

**方法一：Alertmanager 静默**
1. http://8.140.237.169:9093 → Silences → New Silence
2. Matchers 填 `alertname=要关闭的告警名`
3. 设置时长，创建

**方法二：修改 Prometheus 规则**
```bash
# SSH 到服务器
sudo vi /usr/local/prometheus/prometheus-3.5.1.linux-amd64/rules/taskmanager_alerts.yml
# 注释掉对应规则（行首加 #）
curl -X POST http://localhost:9090/-/reload
```

### 6.2 修改告警阈值

```bash
# SSH 到服务器
sudo vi /usr/local/prometheus/prometheus-3.5.1.linux-amd64/rules/taskmanager_alerts.yml
# 修改对应规则的 expr 或 for 值
curl -X POST http://localhost:9090/-/reload
```

常用阈值参考：

| 指标 | 警告阈值 | 严重阈值 |
|------|---------|---------|
| 内存使用率 | >80% | >90% |
| CPU 使用率 | >80% | >95% |
| 磁盘使用率 | >80% | >90% |
| I/O 等待 | >20% | >30% |
| HTTP 5xx 错误率 | >5% | >10% |
| API 延迟 P95 | >2s | >5s |

### 6.3 修改通知邮箱

```bash
sudo vi /usr/local/alertmanager/alertmanager.yml
# 修改 email_configs 中的 to 字段
sudo systemctl restart alertmanager
```

### 6.4 重启监控服务

```bash
# Prometheus
sudo systemctl restart prometheus

# Alertmanager
sudo systemctl restart alertmanager

# Grafana
sudo systemctl restart grafana-server

# Node Exporter
sudo systemctl restart node_exporter

# MySQL Exporter
sudo systemctl restart mysqld_exporter

# Redis Exporter
sudo systemctl restart redis_exporter
```

### 6.5 检查服务状态

```bash
# 一键检查所有监控服务
for svc in prometheus alertmanager grafana-server node_exporter mysqld_exporter redis_exporter; do
  status=$(systemctl is-active $svc 2>/dev/null || echo "not-found")
  echo "$svc: $status"
done
```
