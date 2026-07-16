# TaskManager 服务器资源优化运维文档

## 一、服务器资源概况

### 1.1 硬件配置

| 项目 | 规格 |
|------|------|
| CPU | 阿里云 ECS（2 核） |
| 内存 | **1.8 GB**（关键瓶颈） |
| 磁盘 | 云盘（I/O 性能有限） |
| Swap | 2 GB（已配置） |
| 操作系统 | CentOS / RHEL |

### 1.2 当前资源分配总览

```
总内存: 1798 MB
├── MySQL          ~370 MB  (20.5%)  ← 最大占用
├── Grafana        ~122 MB  (6.8%)
├── Gunicorn x2    ~135 MB  (7.5%)
├── Docker Daemon  ~54 MB   (3.0%)
├── Prometheus     ~50 MB   (2.8%)
├── 阿里云监控      ~43 MB   (2.4%)
├── Alertmanager   ~22 MB   (1.2%)
├── 其他系统进程     ~82 MB   (4.6%)
└── 可用内存        ~920 MB  (51.2%)
```

---

## 二、已完成的优化措施

### 2.1 Docker 容器内存限制

| 容器 | 优化前 | 优化后 | 节省 |
|------|--------|--------|------|
| MySQL | 512M | 384M | 128M |
| Redis | 192M | 96M | 96M |
| Backend | 512M | 256M | 256M |
| Frontend | 128M | 64M | 64M |
| **合计** | **1344M** | **800M** | **544M** |

### 2.2 MySQL 参数优化

| 参数 | 优化前 | 优化后 | 说明 |
|------|--------|--------|------|
| innodb_buffer_pool_size | 256M | 128M | 单用户无需大缓冲池 |
| innodb_log_file_size | 64M | 32M | 减少日志文件大小 |
| max_connections | 200 | 30 | 单用户最多 5-10 个连接 |

### 2.3 Redis 参数优化

| 参数 | 优化前 | 优化后 | 说明 |
|------|--------|--------|------|
| maxmemory | 128mb | 64mb | 单用户缓存数据量小 |

### 2.4 Gunicorn 参数优化

| 参数 | 优化前 | 优化后 | 说明 |
|------|--------|--------|------|
| workers | 4 | 2 | 单用户无需多 worker |
| log-level | info | warning | 减少日志 I/O |

### 2.5 SQLAlchemy 连接池优化

| 参数 | 优化前 | 优化后 | 说明 |
|------|--------|--------|------|
| pool_size | 20 | 5 | 每个 worker 最多 5 连接 |
| max_overflow | 10 | 3 | 最多溢出 3 个连接 |

### 2.6 Prometheus 采集间隔优化

| 参数 | 优化前 | 优化后 | 说明 |
|------|--------|--------|------|
| scrape_interval | 15s | 30s | 减少采集频率，降低磁盘 I/O |
| evaluation_interval | 15s | 30s | 减少规则评估频率 |

---

## 三、进一步可削减项

### 3.1 停止旧 mysql8 容器（强烈建议）

之前服务器上有一个独立的 mysql8 容器（端口 3307），占用约 350MB 内存。如果不再使用，立即停掉：

```bash
# 检查是否还在运行
docker ps -a | grep mysql8

# 停止并删除
docker stop mysql8
docker rm mysql8

# 清理其数据卷（确认不再需要后）
docker volume ls | grep mysql
# docker volume rm <volume_name>
```

**预计节省：~350 MB 内存**

### 3.2 Grafana 资源限制

Grafana 是 RPM 安装的，默认没有内存限制。可以通过 systemd 限制：

```bash
sudo mkdir -p /etc/systemd/system/grafana-server.service.d/
sudo tee /etc/systemd/system/grafana-server.service.d/limits.conf << 'EOF'
[Service]
MemoryMax=150M
MemoryHigh=120M
EOF

sudo systemctl daemon-reload
sudo systemctl restart grafana-server
```

**预计节省：~30 MB 内存**（防止 Grafana 内存膨胀）

### 3.3 Prometheus 数据保留缩短

默认保留 15 天数据，单用户场景 7 天足够：

```bash
# 编辑 Prometheus systemd 服务
sudo systemctl edit prometheus

# 添加参数
[Service]
ExecStart=
ExecStart=/usr/local/prometheus/prometheus-3.5.1.linux-amd64/prometheus \
    --config.file=/usr/local/prometheus/prometheus-3.5.1.linux-amd64/prometheus.yml \
    --storage.tsdb.path=/var/lib/prometheus/data \
    --storage.tsdb.retention.time=7d \
    --web.enable-admin-api

sudo systemctl daemon-reload
sudo systemctl restart prometheus
```

**预计节省：~50% 磁盘占用**

### 3.4 Alertmanager 调试日志关闭

当前 Alertmanager 以 `--log.level=debug` 运行，会产生大量日志 I/O：

```bash
# 查看当前启动参数
cat /proc/$(pgrep -f alertmanager)/cmdline | tr '\0' ' '

# 修改为 info 级别
sudo systemctl edit alertmanager

[Service]
ExecStart=
ExecStart=/usr/local/alertmanager/alertmanager \
    --config.file=/usr/local/alertmanager/alertmanager.yml \
    --log.level=info

sudo systemctl daemon-reload
sudo systemctl restart alertmanager
```

**预计节省：减少磁盘 I/O 写入**

### 3.5 阿里云监控组件（可选）

阿里云安骑士（AliYunDunMonitor、argusagent）占用约 60MB 内存。如果不需要云监控：

```bash
# 查看阿里云组件
ps aux | grep -E 'AliYun|argus|aegis'

# 停止（谨慎操作，会影响云监控告警）
# /usr/local/aegis/aegis_update --uninstall
```

**预计节省：~60 MB 内存**（建议保留，除非内存极度紧张）

---

## 四、日常资源监控

### 4.1 快速检查脚本

保存为 `/usr/local/bin/check-resources`：

```bash
#!/bin/bash
echo "========== 内存使用 =========="
free -h

echo ""
echo "========== Docker 容器资源 =========="
docker stats --no-stream --format "table {{.Name}}\t{{.CPUPerc}}\t{{.MemUsage}}\t{{.MemPerc}}"

echo ""
echo "========== 磁盘使用 =========="
df -h / /var/lib/docker

echo ""
echo "========== CPU I/O 等待 =========="
top -b -n 1 | head -5 | grep "Cpu(s)"

echo ""
echo "========== Swap 使用 =========="
swapon --show
cat /proc/swaps
```

```bash
chmod +x /usr/local/bin/check-resources
```

### 4.2 关键指标阈值

| 指标 | 正常 | 警告 | 危险 | 处理方式 |
|------|------|------|------|----------|
| 内存使用率 | < 70% | 70-85% | > 85% | 检查进程，考虑重启 |
| Swap 使用 | 0 | > 100MB | > 500MB | 排查内存泄漏 |
| CPU wa (I/O等待) | < 5% | 5-20% | > 30% | 检查磁盘 I/O |
| 磁盘使用率 | < 70% | 70-85% | > 90% | 清理日志和数据 |
| Docker 容器内存 | < 限制的 80% | 80-95% | > 95% | 重启容器 |

### 4.3 定时监控（crontab）

```bash
# 每 5 分钟检查一次，异常时写入日志
*/5 * * * * MEM=$(free | awk '/Mem:/{printf "%.0f", $3/$2*100}'); if [ "$MEM" -gt 85 ]; then echo "[$(date)] 内存使用率 ${MEM}% 过高" >> /var/log/resource-alert.log; docker stats --no-stream >> /var/log/resource-alert.log; fi
```

---

## 五、故障应急处理

### 5.1 内存耗尽（OOM）

**症状**：系统卡死、服务无响应、进程被 kill

```bash
# 1. 检查 OOM 记录
dmesg | grep -i "oom\|killed process" | tail -10

# 2. 立即释放内存
# 停止非关键容器
docker stop taskmanager-frontend  # 前端可暂时停

# 3. 清理系统缓存
sync && echo 3 > /proc/sys/vm/drop_caches

# 4. 检查 Swap 是否生效
free -h | grep Swap
```

### 5.2 磁盘 I/O 爆满

**症状**：CPU wa > 30%，系统响应极慢

```bash
# 1. 定位高 I/O 进程
iotop -o -d 3 -n 5

# 2. 如果是 MySQL 崩溃恢复
# 等待恢复完成，不要强制重启
docker logs taskmanager-mysql --tail 20

# 3. 如果是 Prometheus 写入过多
# 临时停止 Prometheus
sudo systemctl stop prometheus
# 等系统恢复后再启动
sudo systemctl start prometheus

# 4. 检查是否有大文件被频繁读写
lsof | grep -c REG  # 打开的文件数
```

### 5.3 MySQL 启动失败

**症状**：`container taskmanager-mysql is unhealthy`

```bash
# 1. 查看日志
docker logs taskmanager-mysql --tail 50

# 2. 如果是内存不足导致
# 检查容器是否被 OOM Kill
dmesg | grep -i "killed" | grep mysql

# 3. 临时增加内存限制
# 编辑 docker-compose.yml，将 MySQL memory 从 384M 增加到 448M
# docker compose up -d mysql

# 4. 如果是数据损坏
docker compose exec mysql mysqld --tcheuristic=ROLLBACK
```

### 5.4 服务全面恢复顺序

当服务器资源耗尽需要全面重启时，按以下顺序操作：

```bash
# 1. 停止所有容器
cd /home/taskmanager
docker compose down

# 2. 清理系统缓存
sync && echo 3 > /proc/sys/vm/drop_caches

# 3. 确认内存可用
free -h

# 4. 按顺序启动（MySQL 最先，等它健康后再启动其他）
docker compose up -d mysql
sleep 30
docker compose ps mysql  # 确认 healthy

docker compose up -d redis
sleep 5

docker compose up -d backend
sleep 10

docker compose up -d frontend
```

---

## 六、资源优化配置文件参考

### 6.1 docker-compose.yml 关键配置

```yaml
# 当前优化后的配置
services:
  mysql:
    command: >
      --max-connections=30
      --innodb-buffer-pool-size=128M
      --innodb-log-file-size=32M
    deploy:
      resources:
        limits:
          memory: 384M

  redis:
    command: >
      redis-server
      --maxmemory 64mb
      --maxmemory-policy allkeys-lru
    deploy:
      resources:
        limits:
          memory: 96M

  backend:
    deploy:
      resources:
        limits:
          memory: 256M

  frontend:
    deploy:
      resources:
        limits:
          memory: 64M
```

### 6.2 Gunicorn 启动参数

```dockerfile
CMD ["gunicorn", \
     "--bind", "0.0.0.0:5000", \
     "--workers", "2", \
     "--threads", "2", \
     "--timeout", "120", \
     "--access-logfile", "-", \
     "--error-logfile", "-", \
     "--log-level", "warning", \
     "run:app"]
```

### 6.3 SQLAlchemy 连接池

```python
# ProductionConfig
SQLALCHEMY_ENGINE_OPTIONS = {
    'pool_size': 5,        # 常驻连接数
    'max_overflow': 3,     # 最大溢出连接
    'pool_recycle': 1800,  # 连接回收时间（秒）
    'pool_pre_ping': True, # 连接健康检查
}
```

### 6.4 Prometheus 采集配置

```yaml
global:
  scrape_interval: 30s      # 采集间隔（原 15s）
  evaluation_interval: 30s  # 规则评估间隔（原 15s）
```

---

## 七、优化效果对比

### 7.1 内存占用对比

| 场景 | 优化前 | 优化后 | 节省 |
|------|--------|--------|------|
| Docker 容器限制总和 | 1344M | 800M | 544M |
| MySQL 实际占用 | ~500M | ~370M | 130M |
| Gunicorn 实际占用 | ~270M | ~135M | 135M |
| 预估总内存占用 | ~1400M | ~870M | **530M** |

### 7.2 磁盘 I/O 对比

| 场景 | 优化前 | 优化后 |
|------|--------|--------|
| Prometheus 采集频率 | 15s | 30s |
| Prometheus 数据保留 | 15d | 7d |
| Gunicorn 日志级别 | info | warning |
| Alertmanager 日志级别 | debug | info |

### 7.3 如果进一步停掉旧 mysql8 容器

| 场景 | 当前 | 停掉 mysql8 后 |
|------|------|----------------|
| 总内存占用 | ~870M | **~520M** |
| 可用内存 | ~930M | **~1280M** |
| 内存使用率 | ~48% | **~29%** |

---

## 八、定期维护任务

### 8.1 每日检查

```bash
# 快速资源检查
check-resources

# 检查 Docker 容器健康
docker compose ps
```

### 8.2 每周检查

```bash
# 清理 Docker 无用镜像和容器
docker system prune -f

# 检查磁盘空间
df -h

# 检查 Prometheus 数据大小
du -sh /var/lib/prometheus/data/

# 检查日志大小
du -sh /var/log/
journalctl --disk-usage
```

### 8.3 每月检查

```bash
# 清理旧日志
journalctl --vacuum-time=7d

# 清理 Docker 卷
docker volume prune -f

# 检查备份是否正常
ls -la /home/taskmanager/backups/monitoring/

# 更新安全补丁
yum update -y --security
```

---

## 九、配置变更记录

| 日期 | 变更内容 | 变更前 | 变更后 | 操作人 |
|------|----------|--------|--------|--------|
| 2026-06-03 | Gunicorn workers | 4 | 2 | - |
| 2026-06-03 | Gunicorn log-level | info | warning | - |
| 2026-06-03 | MySQL buffer_pool | 256M | 128M | - |
| 2026-06-03 | MySQL max_connections | 200 | 30 | - |
| 2026-06-03 | MySQL memory limit | 512M | 384M | - |
| 2026-06-03 | Redis maxmemory | 128mb | 64mb | - |
| 2026-06-03 | Redis memory limit | 192M | 96M | - |
| 2026-06-03 | Backend memory limit | 512M | 256M | - |
| 2026-06-03 | Frontend memory limit | 128M | 64M | - |
| 2026-06-03 | SQLAlchemy pool_size | 20 | 5 | - |
| 2026-06-03 | SQLAlchemy max_overflow | 10 | 3 | - |
| 2026-06-03 | Prometheus scrape_interval | 15s | 30s | - |
| 2026-06-03 | Prometheus evaluation_interval | 15s | 30s | - |
| 2026-06-03 | MySQL healthcheck start_period | 30s | 60s | - |
