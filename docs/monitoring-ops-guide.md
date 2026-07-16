# TaskManager 监控告警系统运维文档

> 版本：v2.0
> 更新日期：2026-06-09
> 适用环境：阿里云 ECS + Prometheus 3.5.1 + Grafana 12.4.2 + Alertmanager 0.31.1

---

## 目录

- [一、监控告警系统概述](#一监控告警系统概述)
- [二、系统架构与组件清单](#二系统架构与组件清单)
- [三、部署与配置指南](#三部署与配置指南)
- [四、告警规则详解](#四告警规则详解)
- [五、告警通知配置](#五告警通知配置)
- [六、Grafana 仪表盘](#六grafana-仪表盘)
- [七、日常运维操作](#七日常运维操作)
- [八、性能压测指南](#八性能压测指南)
- [九、监控数据备份与恢复](#九监控数据备份与恢复)
- [十、故障排查与常见问题](#十故障排查与常见问题)

---

## 一、监控告警系统概述

### 1.1 系统简介

TaskManager 监控告警系统基于 Prometheus + Grafana + Alertmanager 构建，实现对业务应用、数据库、缓存和宿主机的全链路监控，通过邮件和钉钉机器人双通道发送告警通知。

### 1.2 监控覆盖范围

| 监控对象 | 采集方式 | 关键指标 |
|----------|----------|----------|
| 宿主机 | Node Exporter | CPU、内存、磁盘、网络、I/O Wait |
| MySQL 数据库 | MySQLd Exporter | 连接数、QPS、慢查询、Buffer Pool |
| Redis 缓存 | Redis Exporter | 内存使用、命中率、连接数、阻塞客户端 |
| Flask 后端 | prometheus-flask-exporter | 请求速率、响应延迟、错误率、端点分布 |

### 1.3 告警通知通道

| 通道 | 配置 | 适用级别 |
|------|------|----------|
| 邮件 | 163 邮箱 SMTP（smtp.163.com:465） | critical + warning |
| 钉钉机器人 | prometheus-webhook-dingtalk 中转（:8060） | critical + warning + info |

---

## 二、系统架构与组件清单

### 2.1 监控架构图

```
┌─────────────────────────────────────────────────────────────┐
│                       被监控目标                              │
│                                                              │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐   │
│  │ 宿主机    │  │ MySQL    │  │ Redis    │  │ Flask    │   │
│  │ :9100    │  │ :9104    │  │ :9121    │  │ :5000    │   │
│  │ Node     │  │ MySQLd   │  │ Redis    │  │ Flask    │   │
│  │ Exporter │  │ Exporter │  │ Exporter │  │ Metrics  │   │
│  └────┬─────┘  └────┬─────┘  └────┬─────┘  └────┬─────┘   │
│       │              │              │              │          │
└───────┼──────────────┼──────────────┼──────────────┼──────────┘
        │              │              │              │
        ▼              ▼              ▼              ▼
┌─────────────────────────────────────────────────────────────┐
│                    Prometheus (:9090)                         │
│  采集间隔: 30s | 评估间隔: 30s | 数据保留: 15d               │
│  告警规则: rules/taskmanager_alerts.yml (13条)               │
└──────────────────────┬──────────────────────────────────────┘
                       │ 告警
                       ▼
┌─────────────────────────────────────────────────────────────┐
│                  Alertmanager (:9093)                         │
│  分组/抑制/路由 → 邮件 + 钉钉                                │
└────────┬──────────────────────────────────┬─────────────────┘
         │                                  │
         ▼                                  ▼
┌─────────────────┐              ┌──────────────────────┐
│  邮件通知        │              │  钉钉机器人           │
│  163 SMTP       │              │  dingtalk-webhook    │
│  :465           │              │  :8060               │
└─────────────────┘              └──────────────────────┘
```

### 2.2 组件清单

| 组件 | 版本 | 安装路径 | 端口 | 启动方式 |
|------|------|----------|------|----------|
| Prometheus | 3.5.1 | `/usr/local/prometheus/prometheus-3.5.1.linux-amd64/` | 9090 | systemd |
| Grafana | 12.4.2 | `/usr/share/grafana/`（RPM） | 3000 | systemd |
| Alertmanager | 0.31.1 | `/usr/local/alertmanager/` | 9093 | systemd |
| Node Exporter | - | `/usr/local/node_exporter/` | 9100 | systemd |
| MySQLd Exporter | - | `/usr/local/mysqld_exporter/` | 9104 | systemd |
| Redis Exporter | - | `/usr/local/redis_exporter` | 9121 | systemd |
| Dingtalk Webhook | 2.1.0 | `/usr/local/dingtalk-webhook/` | 8060 | systemd |

### 2.3 配置文件清单

| 文件 | 路径 | 说明 |
|------|------|------|
| Prometheus 主配置 | `/usr/local/prometheus/prometheus-3.5.1.linux-amd64/prometheus.yml` | 采集目标、规则加载 |
| 告警规则 | `/usr/local/prometheus/prometheus-3.5.1.linux-amd64/rules/taskmanager_alerts.yml` | 13 条告警规则 |
| Alertmanager 配置 | `/usr/local/alertmanager/alertmanager.yml` | 路由、通知、抑制 |
| 邮件模板 | `/usr/local/alertmanager/templates/*.tmpl` | 邮件 HTML 模板 |
| Dingtalk 配置 | `/usr/local/dingtalk-webhook/config.yml` | 钉钉机器人 Token/Secret |
| Dingtalk 模板 | `/usr/local/dingtalk-webhook/template.tmpl` | 钉钉消息模板 |
| Grafana 数据源 | `/etc/grafana/provisioning/datasources/` | Prometheus 数据源 |
| Grafana 仪表盘 | `/var/lib/grafana/dashboards/` | JSON 仪表盘文件 |
| MySQL Exporter 配置 | `/etc/.mysqld_exporter.cnf` | MySQL 连接信息 |

---

## 三、部署与配置指南

### 3.1 Exporter 部署

#### Node Exporter（宿主机系统指标）

```bash
# systemd 服务文件: /etc/systemd/system/node_exporter.service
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

# 验证
curl -s http://localhost:9100/metrics | head -5
```

#### MySQLd Exporter（数据库指标）

```bash
# 1. 创建 MySQL 监控用户
docker exec -it taskmanager-mysql mysql -u root -p -e "
CREATE USER IF NOT EXISTS 'exporter'@'%' IDENTIFIED BY 'ExporterPass2026';
GRANT PROCESS, REPLICATION CLIENT, SELECT ON *.* TO 'exporter'@'%';
FLUSH PRIVILEGES;
"

# 2. 创建连接配置（注意端口 3308）
cat > /etc/.mysqld_exporter.cnf << 'EOF'
[client]
user=exporter
password=ExporterPass2026
host=localhost
port=3308
EOF
chmod 600 /etc/.mysqld_exporter.cnf

# 3. systemd 服务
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
  --collect.global_variables

[Install]
WantedBy=multi-user.target

# 验证
curl -s http://localhost:9104/metrics | grep mysql_up
```

#### Redis Exporter（缓存指标）

```bash
# systemd 服务（注意端口 6380）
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

# 验证
curl -s http://localhost:9121/metrics | grep redis_up
```

### 3.2 后端 Metrics 端点

后端使用 `GunicornInternalPrometheusMetrics`（支持 Gunicorn 多 worker 模式），暴露 `/metrics` 端点。

```bash
# 验证
curl -s http://localhost:5000/metrics | head -30

# 应看到 flask_http_request_total、flask_http_request_duration_seconds 等指标
```

**关键配置**：
- `PROMETHEUS_MULTIPROC_DIR` 环境变量已配置（docker-compose.yml）
- Dockerfile 中启动前清理多进程目录：`rm -rf $PROMETHEUS_MULTIPROC_DIR/*`

### 3.3 Prometheus 配置

```yaml
# /usr/local/prometheus/prometheus-3.5.1.linux-amd64/prometheus.yml
global:
  scrape_interval: 30s
  scrape_timeout: 10s
  evaluation_interval: 30s
  external_labels:
    project: taskmanager
    environment: production

alerting:
  alertmanagers:
    - static_configs:
        - targets: ['localhost:9093']

rule_files:
  - 'rules/taskmanager_alerts.yml'

scrape_configs:
  - job_name: 'taskmanager-backend'
    metrics_path: '/metrics'
    scrape_interval: 30s
    static_configs:
      - targets: ['localhost:5000']
        labels:
          service: 'backend'
          app: 'taskmanager'

  - job_name: 'taskmanager-mysql'
    scrape_interval: 30s
    static_configs:
      - targets: ['localhost:9104']
        labels:
          service: 'mysql'
          app: 'taskmanager'

  - job_name: 'taskmanager-redis'
    scrape_interval: 30s
    static_configs:
      - targets: ['localhost:9121']
        labels:
          service: 'redis'
          app: 'taskmanager'

  - job_name: 'node'
    scrape_interval: 30s
    static_configs:
      - targets: ['localhost:9100']
        labels:
          service: 'host'
          app: 'taskmanager'
```

### 3.4 钉钉 Webhook 中转服务

```yaml
# /usr/local/dingtalk-webhook/config.yml
targets:
  critical:
    url: https://oapi.dingtalk.com/robot/send?access_token=<TOKEN>
    secret: <SECRET>
    mention:
      all: true    # @所有人

  warning:
    url: https://oapi.dingtalk.com/robot/send?access_token=<TOKEN>
    secret: <SECRET>

  info:
    url: https://oapi.dingtalk.com/robot/send?access_token=<TOKEN>
    secret: <SECRET>

templates:
  - /usr/local/dingtalk-webhook/template.tmpl
```

```bash
# systemd 服务: /etc/systemd/system/dingtalk-webhook.service
[Unit]
Description=DingTalk Webhook for Alertmanager
After=network.target

[Service]
Type=simple
ExecStart=/usr/local/dingtalk-webhook/prometheus-webhook-dingtalk \
  --config.file=/usr/local/dingtalk-webhook/config.yml
Restart=always

[Install]
WantedBy=multi-user.target
```

### 3.5 监控进程保护

为防止业务容器资源耗尽时监控服务被杀，已配置 systemd override：

```bash
# /etc/systemd/system/prometheus.service.d/protect.conf
[Service]
OOMScoreAdjust=-1000    # 几乎不被 OOM Killer 杀死
CPUWeight=1024          # 优先获得 CPU 时间
MemoryHigh=256M
MemoryMax=300M

# /etc/systemd/system/grafana-server.service.d/protect.conf
[Service]
OOMScoreAdjust=-1000
CPUWeight=1024
MemoryHigh=200M
MemoryMax=256M

# /etc/systemd/system/alertmanager.service.d/protect.conf
[Service]
OOMScoreAdjust=-1000
CPUWeight=512
MemoryHigh=64M
MemoryMax=96M

# /etc/systemd/system/dingtalk-webhook.service.d/protect.conf
[Service]
OOMScoreAdjust=-900
CPUWeight=256
MemoryHigh=16M
MemoryMax=32M
```

修改后执行：`systemctl daemon-reload && systemctl restart prometheus grafana-server alertmanager dingtalk-webhook`

---

## 四、告警规则详解

### 4.1 告警级别定义

| 级别 | 含义 | 通知方式 | 响应要求 |
|------|------|---------|---------|
| **critical** | 服务中断或即将中断 | 邮件 + 钉钉@所有人 | 5 分钟内响应 |
| **warning** | 指标异常，需要关注 | 邮件 + 钉钉 | 30 分钟内查看 |
| **info** | 信息通知 | 仅钉钉 | 无需立即处理 |

### 4.2 全部告警规则

#### Critical 级别（4 条）

| 告警名称 | 触发条件 | 持续时间 | 场景说明 |
|---------|---------|---------|---------|
| **ServiceDown** | `up == 0` | 1m | 服务不可达，后端/MySQL/Redis 挂了 |
| **HighMemoryUsage** | 内存 > 90% | 2m | 系统可能即将 OOM |
| **HighCPUWait** | I/O Wait > 30% | 3m | 磁盘严重阻塞（历史事故 wa=94.5%） |
| **DiskFull** | 根分区磁盘 > 90% | 5m | 磁盘满了写不进去 |

#### Warning 级别（8 条）

| 告警名称 | 触发条件 | 持续时间 | 场景说明 |
|---------|---------|---------|---------|
| **MemoryWarning** | 内存 > 80% | 5m | 提前预警 |
| **HighCPUUsage** | CPU > 80% | 5m | CPU 使用偏高 |
| **HighErrorRate** | 5xx 错误 > 5% | 3m | 后端代码有问题 |
| **SlowResponseTime** | P95 响应 > 2s | 5m | 性能瓶颈 |
| **HighDatabaseConnections** | MySQL 连接 > 25 | 5m | 连接池可能不够（max=30） |
| **MySQLSlowQueries** | 慢查询 > 0.5/min | 3m | SQL 需要优化 |
| **HighRedisMemoryUsage** | Redis 内存 > 80% | 5m | 缓存即将被驱逐 |
| **DiskUsageWarning** | 根分区磁盘 > 80% | 10m | 磁盘空间预警 |

#### Info 级别（1 条）

| 告警名称 | 触发条件 | 持续时间 | 场景说明 |
|---------|---------|---------|---------|
| **DiskFullPrediction** | 预测 24h 内磁盘满 | 1h | 基于趋势预测 |

### 4.3 告警抑制机制

避免告警风暴，当严重故障发生时只发最关键的告警：

```
场景 1：内存 91%（critical）
  → 触发 critical 级别 HighMemoryUsage
  → 同实例的 warning 级别 MemoryWarning 被抑制
  → 结果：只收到 1 条 critical 告警

场景 2：后端服务挂了
  → 触发 ServiceDown (critical)
  → HighErrorRate 和 SlowResponseTime 被抑制
  → 结果：收到 "服务挂了"，而不是 3 条重复告警
```

### 4.4 告警分组机制

| 级别 | 分组依据 | 合并窗口 | 发送间隔 | 重复间隔 |
|------|---------|---------|---------|---------|
| critical | alertname + instance | 5s | 15s | 30m |
| warning | alertname | 30s | 1m | 2h |
| info | alertname | 5m | 5m | 12h |

---

## 五、告警通知配置

### 5.1 Alertmanager 配置

```yaml
# /usr/local/alertmanager/alertmanager.yml
global:
  resolve_timeout: 5m
  smtp_smarthost: 'smtp.163.com:465'
  smtp_from: 'YOUR_EMAIL@163.com'
  smtp_auth_username: 'YOUR_EMAIL@163.com'
  smtp_auth_password: '<授权码>'
  smtp_require_tls: false

templates:
  - '/usr/local/alertmanager/templates/*.tmpl'

route:
  group_by: ['alertname']
  group_wait: 10s
  group_interval: 30s
  repeat_interval: 1h
  receiver: 'multi-channel-receiver'

  routes:
    # 紧急告警：邮件 + 钉钉(@所有人)
    - match:
        severity: critical
      receiver: 'critical-email'
      group_by: ['alertname', 'instance']
      group_wait: 5s
      group_interval: 15s
      repeat_interval: 30m
      continue: true              # 继续匹配下一条路由

    - match:
        severity: critical
      receiver: 'critical-dingtalk'
      group_by: ['alertname', 'instance']
      group_wait: 5s
      group_interval: 15s
      repeat_interval: 30m

    # 警告告警：邮件 + 钉钉
    - match:
        severity: warning
      receiver: 'warning-email'
      group_by: ['alertname']
      group_interval: 1m
      repeat_interval: 2h
      continue: true

    - match:
        severity: warning
      receiver: 'warning-dingtalk'
      group_by: ['alertname']
      group_interval: 1m
      repeat_interval: 2h

    # 信息告警：仅钉钉
    - match:
        severity: info
      receiver: 'info-dingtalk'
      group_interval: 5m
      repeat_interval: 12h

inhibit_rules:
  - source_matchers: [severity="critical"]
    target_matchers: [severity="warning"]
    equal: [alertname, instance]

  - source_match:
      alertname: 'ServiceDown'
    target_match_re:
      alertname: 'HighErrorRate|SlowResponseTime|HighDatabaseConnections'
    equal: ['instance']

receivers:
  - name: 'multi-channel-receiver'
    email_configs:
      - to: 'YOUR_EMAIL@163.com'
        send_resolved: true
        html: '{{ template "email.html" . }}'
    webhook_configs:
      - url: 'http://localhost:8060/dingtalk/warning/send'
        send_resolved: true

  - name: 'critical-email'
    email_configs:
      - to: 'YOUR_EMAIL@163.com'
        send_resolved: true
        html: '{{ template "email.html" . }}'
        headers:
          Subject: '[紧急] TaskManager 告警 - {{ .GroupLabels.alertname }}'

  - name: 'critical-dingtalk'
    webhook_configs:
      - url: 'http://localhost:8060/dingtalk/critical/send'
        send_resolved: true

  - name: 'warning-email'
    email_configs:
      - to: 'YOUR_EMAIL@163.com'
        send_resolved: true
        html: '{{ template "email.html" . }}'
        headers:
          Subject: '[警告] TaskManager 告警 - {{ .GroupLabels.alertname }}'

  - name: 'warning-dingtalk'
    webhook_configs:
      - url: 'http://localhost:8060/dingtalk/warning/send'
        send_resolved: true

  - name: 'info-dingtalk'
    webhook_configs:
      - url: 'http://localhost:8060/dingtalk/info/send'
        send_resolved: false
```

### 5.2 通知通道汇总

| 告警级别 | 邮件 | 钉钉 | @所有人 | 重复频率 |
|---------|------|------|---------|---------|
| Critical | ✅ | ✅ | ✅ | 30 分钟 |
| Warning | ✅ | ✅ | - | 2 小时 |
| Info | - | ✅ | - | 12 小时 |

### 5.3 测试告警通知

```bash
# 使用 v2 API 发送测试告警
curl -X POST http://localhost:9093/api/v2/alerts \
  -H "Content-Type: application/json" \
  -d '[{
    "labels": {"alertname": "TestAlert", "severity": "warning", "instance": "test"},
    "annotations": {"summary": "测试告警", "description": "验证通知通道"},
    "startsAt": "'$(date -u +%Y-%m-%dT%H:%M:%S.000Z)'"
  }]'

# 检查钉钉 webhook 日志
journalctl -u dingtalk-webhook --since "1 min ago" --no-pager

# 检查活跃告警
curl -s http://localhost:9093/api/v2/alerts | python3 -m json.tool
```

---

## 六、Grafana 仪表盘

### 6.1 访问地址

| 服务 | 地址 | 账号 |
|------|------|------|
| Grafana | http://8.140.237.169:3000 | admin |
| Prometheus | http://8.140.237.169:9090 | 无需认证 |
| Alertmanager | http://8.140.237.169:9093 | 无需认证 |

### 6.2 TaskManager Overview 仪表盘

仪表盘包含以下面板组：

| 面板组 | 面板 | 关注指标 | 告警阈值 |
|--------|------|----------|----------|
| **服务概览** | 4 个状态卡 | 后端/MySQL/Redis/宿主机在线状态 | down 即告警 |
| **系统资源** | CPU 使用率 | 特别关注 I/O Wait 线 | wa>30% critical |
| **系统资源** | 内存使用 | Used vs Total | >90% critical |
| **系统资源** | 磁盘使用率 | 根分区占用 | >90% critical |
| **系统资源** | 系统负载 | 1m/5m/15m 负载趋势 | - |
| **应用性能** | API 请求速率 | 按状态码区分 | 5xx>5% warning |
| **应用性能** | 响应时间 P50/P95/P99 | API 延迟分布 | P95>2s warning |
| **应用性能** | 错误率 | 5xx 占比 | >5% warning |
| **应用性能** | 端点请求量 Top10 | 哪些 API 最活跃 | - |
| **数据库监控** | MySQL 连接数 | 当前活跃连接 | >25 warning |
| **数据库监控** | 查询速率 QPS | 每秒查询数 | - |
| **数据库监控** | InnoDB Buffer Pool | 缓冲池使用 | - |
| **Redis 监控** | 内存使用率 | 缓存内存占用 | >80% warning |
| **Redis 监控** | 连接数/阻塞客户端 | 是否有阻塞 | - |
| **Redis 监控** | 命令速率/命中率 | 缓存效率 | - |

### 6.3 常用 PromQL 查询

```promql
# CPU 使用率
(1 - avg(rate(node_cpu_seconds_total{mode="idle"}[5m]))) * 100

# 内存使用率
(1 - (node_memory_MemAvailable_bytes / node_memory_MemTotal_bytes)) * 100

# I/O Wait
avg(rate(node_cpu_seconds_total{mode="iowait"}[5m])) * 100

# 磁盘使用率
(1 - (node_filesystem_avail_bytes{mountpoint="/"} / node_filesystem_size_bytes{mountpoint="/"})) * 100

# 后端 5xx 错误率
(sum(rate(flask_http_request_total{status=~"5.."}[5m])) / sum(rate(flask_http_request_total[5m]))) * 100

# 后端 P95 响应时间
histogram_quantile(0.95, sum(rate(flask_http_request_duration_seconds_bucket[5m])) by (le))

# MySQL 连接数
mysql_global_status_threads_connected

# Redis 内存使用率
(redis_memory_used_bytes / redis_memory_max_bytes) * 100

# 服务在线状态
up{job=~"taskmanager.*|node"}
```

### 6.4 导入/更新仪表盘

```bash
# 方式一：Web 界面导入
# Dashboards → New → Import → Upload JSON file

# 方式二：API 导入
# 先获取数据源 UID
DATASOURCE_UID=$(curl -s -u admin:密码 http://localhost:3000/api/datasources | \
  python3 -c "import sys,json; ds=json.load(sys.stdin); print([d['uid'] for d in ds if d['type']=='prometheus'][0])")

# 替换 JSON 中的数据源 UID
sed -i "s/\"uid\": \"prometheus\"/\"uid\": \"$DATASOURCE_UID\"/g" taskmanager-overview.json

# 导入
curl -X POST -u admin:密码 -H "Content-Type: application/json" \
  -d "{\"dashboard\": $(cat taskmanager-overview.json), \"overwrite\": true}" \
  http://localhost:3000/api/dashboards/db
```

---

## 七、日常运维操作

### 7.1 查看监控状态

```bash
# 检查所有 Exporter 是否在线
curl -s http://localhost:9100/metrics | head -1   # Node Exporter
curl -s http://localhost:9104/metrics | head -1   # MySQL Exporter
curl -s http://localhost:9121/metrics | head -1   # Redis Exporter
curl -s http://localhost:5000/metrics | head -1   # Flask 后端

# 检查 Prometheus Targets 状态
curl -s http://localhost:9090/api/v1/targets | python3 -m json.tool | grep -E '"job"|"health"'

# 检查活跃告警
curl -s http://localhost:9093/api/v2/alerts | python3 -m json.tool

# 检查 Prometheus 健康状态
curl -s http://localhost:9090/-/healthy

# 检查 Grafana 健康状态
curl -s http://localhost:3000/api/health
```

### 7.2 服务启停

```bash
# 启动/停止/重启监控服务
systemctl start prometheus
systemctl stop prometheus
systemctl restart prometheus

systemctl start grafana-server
systemctl restart grafana-server

systemctl start alertmanager
systemctl restart alertmanager

systemctl start dingtalk-webhook
systemctl restart dingtalk-webhook

systemctl start node_exporter mysqld_exporter redis_exporter
systemctl restart node_exporter mysqld_exporter redis_exporter

# 查看服务状态
systemctl status prometheus grafana-server alertmanager dingtalk-webhook
```

### 7.3 热重载配置

```bash
# Prometheus 热重载（无需重启）
curl -X POST http://localhost:9090/-/reload

# Alertmanager 热重载
curl -X POST http://localhost:9093/-/reload

# 如果热重载失败，手动重启
systemctl restart prometheus
systemctl restart alertmanager
```

### 7.4 修改告警规则

```bash
# 1. 编辑规则文件
vi /usr/local/prometheus/prometheus-3.5.1.linux-amd64/rules/taskmanager_alerts.yml

# 2. 验证语法
/usr/local/prometheus/prometheus-3.5.1.linux-amd64/promtool check rules \
  /usr/local/prometheus/prometheus-3.5.1.linux-amd64/rules/taskmanager_alerts.yml

# 3. 热重载
curl -X POST http://localhost:9090/-/reload

# 4. 验证规则已加载
curl -s 'http://localhost:9090/api/v1/rules' | python3 -m json.tool | grep -E 'alert|name'
```

### 7.5 临时静默告警

计划维护期间临时静默：

```bash
# 通过 API 创建静默（静默 2 小时）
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

# 也可以在 Alertmanager Web UI 操作：http://服务器IP:9093/silences
```

### 7.6 查看 Prometheus 数据保留

```bash
# 查看数据目录大小
du -sh /var/lib/prometheus/data/

# 默认保留 15 天，可在启动参数中修改
# --storage.tsdb.retention.time=15d
```

---

## 八、性能压测指南

### 8.1 压测原则

- **不要在服务器本机压测**：会与业务服务争抢资源，测不出真实结果
- **从外部机器远程压测**：模拟真实用户访问，监控数据更准确
- **监控服务已受保护**：OOMScoreAdjust 和 CPUWeight 确保监控不受影响

### 8.2 Linux 客户端压测工具

#### hey（推荐）

```bash
# 安装
wget https://hey-release.s3.us-east-2.amazonaws.com/hey_linux_amd64
chmod +x hey_linux_amd64 && mv hey_linux_amd64 /usr/local/bin/hey

# 压测登录接口（500请求，20并发）
hey -n 500 -c 20 -m POST -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"your_password"}' \
  http://8.140.237.169:80/api/v1/auth/login

# 压测任务列表（需替换token）
hey -n 1000 -c 50 -H "Authorization: Bearer YOUR_TOKEN" \
  http://8.140.237.169:80/api/v1/tasks
```

#### ab（Apache Bench，系统自带）

```bash
# 安装
yum install -y httpd-tools

# 创建请求体
echo '{"username":"admin","password":"your_password"}' > login.json

# 压测
ab -n 500 -c 20 -p login.json -T "application/json" \
  http://8.140.237.169:80/api/v1/auth/login
```

#### wrk（高并发）

```bash
# 安装
yum install -y git gcc make
git clone https://github.com/wg/wrk.git && cd wrk && make && cp wrk /usr/local/bin/

# 压测（2线程，50连接，30秒）
wrk -t2 -c50 -d30s http://8.140.237.169:80/

# POST 请求需 lua 脚本
cat > post.lua << 'EOF'
wrk.method = "POST"
wrk.body = '{"username":"admin","password":"your_password"}'
wrk.headers["Content-Type"] = "application/json"
EOF
wrk -t2 -c50 -d30s -s post.lua http://8.140.237.169:80/api/v1/auth/login
```

### 8.3 压测时观察监控

压测期间在 Grafana 仪表盘观察：
1. **API 请求速率**：是否达到预期并发
2. **响应时间 P95**：是否超过 2s 告警阈值
3. **错误率**：5xx 是否超过 5%
4. **MySQL 连接数**：是否接近 25 的告警阈值
5. **内存使用率**：是否超过 80%

---

## 九、监控数据备份与恢复

### 9.1 备份策略

| 备份对象 | 路径 | 频率 | 保留周期 |
|----------|------|------|----------|
| Prometheus 配置 | `/usr/local/prometheus/prometheus-3.5.1.linux-amd64/` | 每周日 | 30 天 |
| Prometheus 数据 | `/var/lib/prometheus/data/` | 不备份（太大） | - |
| Alertmanager 配置 | `/usr/local/alertmanager/` | 每周日 | 30 天 |
| Grafana 配置 | `/etc/grafana/` | 每周日 | 30 天 |
| Grafana 数据 | `/var/lib/grafana/` | 每周日 | 30 天 |
| Dingtalk 配置 | `/usr/local/dingtalk-webhook/` | 每周日 | 30 天 |

### 9.2 自动备份脚本

```bash
#!/bin/bash
# 保存为 /home/taskmanager/backup-monitoring.sh
# cron: 0 4 * * 0 /home/taskmanager/backup-monitoring.sh

BACKUP_DIR="/home/taskmanager/backups/monitoring"
DATE=$(date +%Y%m%d)
KEEP_DAYS=30

mkdir -p $BACKUP_DIR

# 1. 备份 Prometheus 配置
tar czf ${BACKUP_DIR}/prometheus_config_${DATE}.tar.gz \
  /usr/local/prometheus/prometheus-3.5.1.linux-amd64/prometheus.yml \
  /usr/local/prometheus/prometheus-3.5.1.linux-amd64/rules/

# 2. 备份 Alertmanager 配置
tar czf ${BACKUP_DIR}/alertmanager_config_${DATE}.tar.gz \
  /usr/local/alertmanager/alertmanager.yml \
  /usr/local/alertmanager/templates/

# 3. 备份 Grafana
tar czf ${BACKUP_DIR}/grafana_${DATE}.tar.gz \
  /etc/grafana/ \
  /var/lib/grafana/

# 4. 备份 Dingtalk 配置
tar czf ${BACKUP_DIR}/dingtalk_config_${DATE}.tar.gz \
  /usr/local/dingtalk-webhook/config.yml \
  /usr/local/dingtalk-webhook/template.tmpl

# 5. 清理过期备份
find ${BACKUP_DIR} -name "*.tar.gz" -mtime +${KEEP_DAYS} -delete

echo "[$(date)] 监控配置备份完成，大小：$(du -sh ${BACKUP_DIR} | cut -f1)"
```

### 9.3 恢复监控配置

```bash
# 恢复 Prometheus 配置
tar xzf /home/taskmanager/backups/monitoring/prometheus_config_YYYYMMDD.tar.gz -C /
systemctl restart prometheus

# 恢复 Alertmanager 配置
tar xzf /home/taskmanager/backups/monitoring/alertmanager_config_YYYYMMDD.tar.gz -C /
systemctl restart alertmanager

# 恢复 Grafana
tar xzf /home/taskmanager/backups/monitoring/grafana_YYYYMMDD.tar.gz -C /
systemctl restart grafana-server

# 恢复 Dingtalk 配置
tar xzf /home/taskmanager/backups/monitoring/dingtalk_config_YYYYMMDD.tar.gz -C /
systemctl restart dingtalk-webhook
```

---

## 十、故障排查与常见问题

### 10.1 Exporter 无法采集数据

```bash
# 检查 Exporter 进程
systemctl status node_exporter mysqld_exporter redis_exporter

# 检查端口是否监听
ss -tlnp | grep -E '9100|9104|9121'

# 手动测试指标端点
curl -s http://localhost:9100/metrics | head -5
curl -s http://localhost:9104/metrics | head -5
curl -s http://localhost:9121/metrics | head -5

# 常见原因：
# 1. Exporter 未启动 → systemctl start xxx
# 2. 端口被占用 → 修改端口或停止冲突服务
# 3. MySQL/Redis 连接失败 → 检查端口映射和密码
```

### 10.2 Prometheus Targets 状态 DOWN

```bash
# 查看 Targets 详情
curl -s http://localhost:9090/api/v1/targets | python3 -m json.tool

# 常见原因：
# 1. Exporter 未运行 → 启动对应 Exporter
# 2. 端口配置错误 → 检查 prometheus.yml 中的 targets
# 3. 防火墙拦截 → 本机通信不需要开放安全组
# 4. 后端 /metrics 返回 404 → 检查 prometheus-flask-exporter 配置
```

### 10.3 后端 /metrics 返回 404

```bash
# 原因：Gunicorn 多 worker 模式下 PrometheusMetrics 不兼容
# 解决：使用 GunicornInternalPrometheusMetrics

# 1. 检查 metrics.py 是否使用正确的类
docker compose exec backend cat /app/app/metrics.py

# 2. 如果需要更新，重新构建镜像
docker compose build backend
docker compose up -d backend

# 3. 验证
curl -s http://localhost:5000/metrics | head -30
```

### 10.4 钉钉告警不发送

```bash
# 1. 检查 dingtalk-webhook 服务
systemctl status dingtalk-webhook

# 2. 检查日志
journalctl -u dingtalk-webhook --since "10 min ago" --no-pager

# 3. 检查 Alertmanager 路由配置
/usr/local/alertmanager/amtool check-config /usr/local/alertmanager/alertmanager.yml

# 4. 手动测试钉钉 webhook
curl -X POST http://localhost:8060/dingtalk/warning/send \
  -H "Content-Type: application/json" \
  -d '{"alerts":[{"status":"firing","labels":{"alertname":"Test"}}]}'

# 5. 检查钉钉机器人 Token 和 Secret 是否正确
cat /usr/local/dingtalk-webhook/config.yml
```

### 10.5 邮件告警不发送

```bash
# 1. 检查 SMTP 配置
grep smtp /usr/local/alertmanager/alertmanager.yml

# 2. 测试 SMTP 连接
python3 -c "
import smtplib
s = smtplib.SMTP_SSL('smtp.163.com', 465)
s.login('YOUR_EMAIL@163.com', '授权码')
print('SMTP 连接成功')
s.quit()
"

# 3. 检查 Alertmanager 日志
journalctl -u alertmanager --since "10 min ago" --no-pager
```

### 10.6 Grafana 仪表盘加载错误

```
TypeError: Cannot read properties of undefined (reading '1')
```

**原因**：仪表盘 JSON 格式与 Grafana 12 不兼容，`stat` 面板的 `mappings` 缺少 `options` 对象。

**解决**：更新仪表盘 JSON，使用 Grafana 12 兼容的 mappings 格式：
```json
// 旧格式（不兼容）
{ "type": "value", "value": "1" }

// 新格式（兼容）
{ "type": "value", "options": { "0": {"text": "DOWN", "color": "red", "index": 1}, "1": {"text": "UP", "color": "green", "index": 0} } }
```

### 10.7 监控服务在压力测试时宕机

**原因**：业务容器耗尽系统资源，监控进程被 OOM Killer 杀死。

**解决**：已配置 systemd override（OOMScoreAdjust=-1000, CPUWeight=1024），确保监控进程优先级高于业务容器。如仍出现问题，检查 override 文件是否生效：

```bash
systemctl show prometheus | grep -E "OOMScoreAdjust|CPUWeight"
```

### 10.8 MySQL/Redis 监控无数据

```bash
# 1. 检查 Exporter 是否运行
systemctl status mysqld_exporter redis_exporter

# 2. 检查端口映射是否正确
docker ps | grep -E "mysql|redis"
# MySQL 应为 3308→3306，Redis 应为 6380→6379

# 3. 检查 Exporter 连接配置
cat /etc/.mysqld_exporter.cnf    # 确认 port=3308
# Redis Exporter 启动参数确认 -redis.addr redis://localhost:6380

# 4. 如果 Docker 容器网络未配置双网络
# 需要在 docker-compose.yml 中给 mysql 和 redis 添加 monitoring-network
```
