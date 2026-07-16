# TaskManager 项目运维文档

> 版本：v2.0
> 更新日期：2026-06-09
> 适用环境：阿里云 ECS（CentOS）+ Docker + Prometheus + Grafana + Alertmanager

---

## 目录

- [一、项目概述](#一项目概述)
- [二、系统架构](#二系统架构)
- [三、部署指南](#三部署指南)
- [四、日常运维操作](#四日常运维操作)
- [五、资源优化配置](#五资源优化配置)
- [六、故障排查与应急处理](#六故障排查与应急处理)
- [七、数据备份与恢复](#七数据备份与恢复)
- [八、安全管理规范](#八安全管理规范)
- [九、版本更新流程](#九版本更新流程)
- [十、常见问题解决方案](#十常见问题解决方案)

---

## 一、项目概述

### 1.1 系统简介

TaskManager 是基于 Flask + Vue 3 的前后端分离任务管理平台，提供用户认证、任务管理、节点系统、数据统计和管理员后台等功能。系统采用 Docker 容器化部署，配合 Prometheus + Grafana + Alertmanager 实现全链路监控告警。

### 1.2 技术栈

| 层级 | 技术 | 版本 |
|------|------|------|
| 前端 | Vue 3 + Vite + Element Plus + ECharts | vue@3.x |
| 后端 | Flask + SQLAlchemy + Gunicorn | Python 3.11 |
| 数据库 | MySQL 8.0 | 8.0.45 |
| 缓存 | Redis 7 (Alpine) | 7.x |
| 反向代理 | Nginx | 1.25 |
| 容器化 | Docker + Docker Compose | v2.27 |
| 监控 | Prometheus + Grafana + Alertmanager | 3.5.1 / 12.4.2 / 0.31.1 |
| 告警通知 | 邮件(163) + 钉钉机器人 | - |

### 1.3 功能模块

| 模块 | 子功能 | API 端点 |
|------|--------|----------|
| 认证系统 | 注册、登录、双Token刷新、个人中心 | `/api/v1/auth/*` |
| 任务管理 | CRUD、优先级、状态、进度自动计算 | `/api/v1/tasks/*` |
| 任务节点 | 树形结构、父子关系、状态管理 | `/api/v1/nodes/*` |
| 附件管理 | 文件上传/下载/删除 | `/api/v1/attachments/*` |
| 数据统计 | 每日趋势、任务分布、优先级占比 | `/api/v1/stats/*` |
| 管理后台 | 用户管理、操作日志审计 | `/api/v1/admin/*` |

### 1.4 权限模型

| 角色 | 权限范围 |
|------|----------|
| 普通用户（user） | 创建/编辑/删除自己的任务和节点，查看统计图表 |
| 管理员（admin） | 全部普通用户权限 + 用户管理 + 操作日志审计 + 系统管理 |

---

## 二、系统架构

### 2.1 服务架构图

```
Internet
  │
  ▼
taskmanager-frontend (Nginx :80)
  │  /api/* → proxy_pass
  ▼
taskmanager-backend (Gunicorn :5000)
  │
  ├──▶ taskmanager-mysql (MySQL 8.0 :3306)
  │
  └──▶ taskmanager-redis (Redis 7 :6379)

宿主机监控组件：
  ├── node_exporter (:9100)
  ├── mysqld_exporter (:9104)
  ├── redis_exporter (:9121)
  ├── Prometheus (:9090)
  ├── Grafana (:3000)
  ├── Alertmanager (:9093)
  └── dingtalk-webhook (:8060)
```

### 2.2 服务清单

#### 业务服务（Docker 容器）

| 服务 | 容器名 | 端口映射 | 内存限制 | 重启策略 |
|------|--------|----------|----------|----------|
| MySQL | taskmanager-mysql | 3308→3306 | 448MB | unless-stopped |
| Redis | taskmanager-redis | 6380→6379 | 96MB | unless-stopped |
| Backend | taskmanager-backend | 5000→5000 | 256MB | unless-stopped |
| Frontend | taskmanager-frontend | 80→80 | 64MB | unless-stopped |

#### 监控服务（宿主机 systemd）

| 服务 | 端口 | 安装路径 | 内存限制 |
|------|------|----------|----------|
| Prometheus | 9090 | `/usr/local/prometheus/prometheus-3.5.1.linux-amd64/` | 300MB |
| Grafana | 3000 | `/usr/share/grafana/`（RPM） | 256MB |
| Alertmanager | 9093 | `/usr/local/alertmanager/` | 96MB |
| Node Exporter | 9100 | `/usr/local/node_exporter/` | 48MB |
| MySQL Exporter | 9104 | `/usr/local/mysqld_exporter/` | 48MB |
| Redis Exporter | 9121 | `/usr/local/redis_exporter` | 48MB |
| Dingtalk Webhook | 8060 | `/usr/local/dingtalk-webhook/` | 32MB |

### 2.3 数据卷清单

| 卷名 | 挂载点 | 用途 | 重要级别 |
|------|--------|------|----------|
| mysql_data | /var/lib/mysql | MySQL 数据文件 | **最高** |
| mysql_conf | /etc/mysql/conf.d | MySQL 自定义配置 | 中 |
| redis_data | /data | Redis AOF 持久化 | 高 |
| uploads | /app/uploads | 用户上传附件 | 高 |

### 2.4 网络架构

Docker Compose 创建自定义桥接网络 `app-network`，子网 `172.28.0.0/16`。MySQL 和 Redis 已配置双网络（app-network + monitoring-network），使宿主机 Exporter 可通过端口映射访问。

| 源 | 目标 | 连接方式 |
|----|------|----------|
| frontend | backend | `http://backend:5000` |
| backend | mysql | `mysql:3306` |
| backend | redis | `redis:6379` |
| 宿主机 Exporter | MySQL | `localhost:3308` |
| 宿主机 Exporter | Redis | `localhost:6380` |

---

## 三、部署指南

### 3.1 服务器环境要求

| 资源 | 最低要求 | 推荐配置 |
|------|----------|----------|
| CPU | 2 核 | 4 核 |
| 内存 | 2 GB（含监控） | 4 GB |
| 磁盘 | 40 GB SSD | 100 GB SSD |
| 操作系统 | CentOS 7+ / Ubuntu 20.04+ | CentOS 8 |

### 3.2 系统初始化

```bash
# 更新系统
yum update -y

# 安装基础工具
yum install -y wget curl git unzip tar

# 配置时区
timedatectl set-timezone Asia/Shanghai

# 安装 Docker
curl -fsSL https://get.docker.com | bash
systemctl enable --now docker

# 配置 Docker 日志轮转（防止日志占满磁盘）
cat > /etc/docker/daemon.json << 'EOF'
{
  "log-driver": "json-file",
  "log-opts": {
    "max-size": "50m",
    "max-file": "3"
  }
}
EOF
systemctl restart docker
```

### 3.3 首次部署

```bash
# 1. 创建项目目录
mkdir -p /home/taskmanager && cd /home/taskmanager

# 2. 上传项目文件（从本地 Windows 执行）
# scp -r ./backend root@服务器IP:/home/taskmanager/
# scp -r ./frontend root@服务器IP:/home/taskmanager/
# scp docker-compose.yml root@服务器IP:/home/taskmanager/
# scp .env.production root@服务器IP:/home/taskmanager/

# 3. 配置环境变量
cp .env.production .env
vi .env  # 修改所有密码和密钥

# 4. 生成随机密钥
echo "SECRET_KEY=$(openssl rand -hex 32)"
echo "JWT_SECRET_KEY=$(openssl rand -hex 32)"

# 5. 停止可能占用 80 端口的服务
systemctl stop nginx httpd 2>/dev/null

# 6. 构建并启动所有服务
docker compose up -d --build

# 7. 等待 MySQL 就绪
sleep 30

# 8. 初始化数据库
docker compose exec backend python -c "
from app import create_app, db
from app.models.user import User, Role
from werkzeug.security import generate_password_hash
app = create_app()
with app.app_context():
    db.create_all()
    if not Role.query.filter_by(name='admin').first():
        db.session.add(Role(name='admin', description='管理员'))
    if not Role.query.filter_by(name='user').first():
        db.session.add(Role(name='user', description='普通用户'))
    if not User.query.filter_by(username='admin').first():
        admin = User(username='admin', email='admin@example.com',
                     password_hash=generate_password_hash('<YOUR_ADMIN_PASSWORD>'), is_active=True)
        admin.roles.append(Role.query.filter_by(name='admin').first())
        db.session.add(admin)
    db.session.commit()
    print('数据库初始化完成')
"

# 9. 配置 Swap（2GB，防止 OOM）
fallocate -l 2G /swapfile
chmod 600 /swapfile
mkswap /swapfile
swapon /swapfile
echo '/swapfile none swap sw 0 0' >> /etc/fstab

# 10. 验证部署
docker compose ps
curl -s http://localhost/ | head -5
```

### 3.4 部署验证清单

| 检查项 | 命令 | 预期结果 |
|--------|------|----------|
| 所有容器运行 | `docker compose ps` | 4 个容器均为 Up |
| MySQL 可连接 | `docker compose exec mysql mysqladmin ping -h localhost -u root -p密码` | mysqld is alive |
| Redis 可连接 | `docker compose exec redis redis-cli -a 密码 ping` | PONG |
| 后端 API 响应 | `curl http://localhost/api/v1/auth/me` | 返回 JSON |
| 前端页面加载 | `curl -s http://localhost/ \| head -5` | 返回 HTML |
| Swap 已启用 | `free -h \| grep Swap` | 显示 2G |

---

## 四、日常运维操作

### 4.1 服务管理

```bash
# 查看所有服务状态
docker compose ps

# 启动/停止/重启
docker compose up -d
docker compose down
docker compose restart backend
docker compose restart mysql

# 查看服务日志
docker compose logs backend --tail=100 -f
docker compose logs mysql --tail=100 -f
docker compose logs --tail=50
```

### 4.2 容器资源监控

```bash
# 实时查看容器资源占用
docker stats --no-stream

# 输出示例：
# NAME                  CPU%   MEM USAGE / LIMIT   MEM%
# taskmanager-backend   0.5%   150MiB / 256MiB     58%
# taskmanager-mysql     2.1%   370MiB / 448MiB     82%
# taskmanager-redis     0.1%   45MiB / 96MiB       46%
# taskmanager-frontend  0.0%   12MiB / 64MiB       18%
```

### 4.3 磁盘空间管理

```bash
# 查看磁盘使用
df -h

# 查看 Docker 磁盘占用
docker system df

# 安全清理（仅清理构建缓存和悬挂镜像）
docker builder prune -f
docker image prune -f

# 全面清理（谨慎！会删除停止的容器和未使用的网络）
docker system prune -f
```

### 4.4 数据库日常操作

```bash
# 进入 MySQL 命令行
docker compose exec mysql mysql -u taskmanager -p密码 taskmanager

# 查看用户/任务数量
docker compose exec mysql mysql -u taskmanager -p密码 -e "SELECT COUNT(*) FROM users;" taskmanager
docker compose exec mysql mysql -u taskmanager -p密码 -e "SELECT COUNT(*) FROM tasks;" taskmanager

# 查看 MySQL 连接数
docker compose exec mysql mysql -u root -p密码 -e "SHOW STATUS LIKE 'Threads_connected';"

# 查看慢查询
docker compose exec mysql mysql -u root -p密码 -e "SELECT * FROM mysql.slow_log ORDER BY start_time DESC LIMIT 10;"
```

### 4.5 Redis 日常操作

```bash
# 进入 Redis 命令行
docker compose exec redis redis-cli -a 密码

# 查看内存使用
docker compose exec redis redis-cli -a 密码 INFO memory

# 查看缓存命中率
docker compose exec redis redis-cli -a 密码 INFO stats | grep keyspace

# 清空缓存（谨慎）
docker compose exec redis redis-cli -a 密码 FLUSHDB
```

### 4.6 日志管理

```bash
# 查看后端错误日志
docker compose logs backend | grep -i "error\|exception\|traceback" | tail -50

# 查看 API 访问日志
docker compose logs backend | grep "POST\|PUT\|DELETE" | tail -50

# Docker 日志轮转已在 /etc/docker/daemon.json 中配置
# 单个日志文件最大 50MB，最多保留 3 个
```

---

## 五、资源优化配置

### 5.1 服务器资源概况

| 项目 | 规格 |
|------|------|
| CPU | 阿里云 ECS（2 核） |
| 内存 | 1.8 GB |
| Swap | 2 GB |
| 操作系统 | CentOS / RHEL |

### 5.2 Docker 容器内存限制

| 容器 | 限制 | 说明 |
|------|------|------|
| MySQL | 448M | innodb_buffer_pool_size=192M, max_connections=30 |
| Redis | 96M | maxmemory=64mb, allkeys-lru 驱逐策略 |
| Backend | 256M | Gunicorn 2 workers + 2 threads |
| Frontend | 64M | Nginx 静态资源服务 |
| **合计** | **864M** | 预留约 1G 给监控和系统 |

### 5.3 MySQL 关键参数

| 参数 | 值 | 说明 |
|------|------|------|
| innodb_buffer_pool_size | 192M | 缓冲池大小 |
| innodb_log_file_size | 48M | 日志文件大小 |
| max_connections | 30 | 最大连接数（单用户足够） |
| slow_query_log | 1 | 开启慢查询日志 |
| long_query_time | 2 | 超过 2 秒记录慢查询 |

### 5.4 监控进程保护（防止 OOM 杀死监控）

```bash
# 已配置的 systemd override 文件
# /etc/systemd/system/prometheus.service.d/protect.conf
#   OOMScoreAdjust=-1000, CPUWeight=1024, MemoryMax=300M

# /etc/systemd/system/grafana-server.service.d/protect.conf
#   OOMScoreAdjust=-1000, CPUWeight=1024, MemoryMax=256M

# /etc/systemd/system/alertmanager.service.d/protect.conf
#   OOMScoreAdjust=-1000, CPUWeight=512, MemoryMax=96M

# /etc/systemd/system/dingtalk-webhook.service.d/protect.conf
#   OOMScoreAdjust=-900, CPUWeight=256, MemoryMax=32M

# /etc/systemd/system/node_exporter.service.d/protect.conf
#   OOMScoreAdjust=-900, CPUWeight=256, MemoryMax=48M
```

**原理**：`OOMScoreAdjust=-1000` 使监控进程几乎不被 OOM Killer 杀死；`CPUWeight=1024` 使监控进程优先获得 CPU 时间。

---

## 六、故障排查与应急处理

### 6.1 故障排查总流程

```
发现问题
  │
  ▼
1. 检查容器状态 ─── docker compose ps
  │
  ▼
2. 查看相关日志 ─── docker compose logs <service> --tail=100
  │
  ▼
3. 定位错误原因 ─── 根据日志中的 Error/Exception/Traceback
  │
  ▼
4. 执行修复操作 ─── 参考下方具体场景
  │
  ▼
5. 验证修复结果 ─── docker compose ps + curl 测试
```

### 6.2 CPU/内存爆满排查（重点）

这是本服务器最常遇到的问题，按以下流程排查：

```bash
# 第一步：看 CPU 100% 是什么成分
top -bn1 | head -5

# 关键看第 3 行的 wa（I/O Wait）值：
#   us/sy 高 → 程序在拼命算，找哪个进程
#   wa 高  → CPU在等磁盘，通常是内存不足导致大量swap
```

**wa 高的排查路径**（历史事故：wa=94.5%）：

```bash
# 1. 检查内存和 Swap
free -h

# 2. 找到占用内存最多的进程
ps aux --sort=-%mem | head -10

# 3. 检查是否有多个 MySQL 实例运行
ps aux | grep mysql

# 4. 如果发现宿主机有多余的 MySQL，停止它
systemctl stop mysqld

# 5. 检查 Docker 容器是否超限
docker stats --no-stream
```

**常见根因**：
- 宿主机多余的 MySQL 服务占用内存
- Docker 容器内存限制过高，总量超过物理内存
- 无 Swap 兜底，内存耗尽后系统卡死

### 6.3 容器无法启动

```bash
# 查看容器退出码
docker inspect --format='{{.State.ExitCode}}' taskmanager-<service>

# 退出码含义：
#   0   - 正常退出
#   1   - 应用错误
#   137 - OOM Killed（内存不足）
#   143 - SIGTERM

# 如果是 OOM，增加内存限制或优化应用
# 强制重建容器
docker compose up -d --force-recreate <service>
```

### 6.4 MySQL 连接失败

```bash
# 检查 MySQL 容器状态
docker compose ps mysql

# 检查 MySQL 日志
docker compose logs mysql --tail=30

# 如果密码错误（数据卷中密码与 .env 不一致）
docker compose exec mysql mysql -u root -p旧密码 -e "
ALTER USER 'taskmanager'@'%' IDENTIFIED BY '新密码';
FLUSH PRIVILEGES;
"

# 如果数据卷损坏（会丢失数据！）
docker compose down
docker volume rm taskmanager_mysql_data
docker compose up -d
```

### 6.5 前端 502 Bad Gateway

```bash
# 检查 80 端口是否被占用
ss -tlnp | grep :80

# 停止占用端口的宿主机 Nginx
systemctl stop nginx

# 检查后端是否可达
docker compose exec frontend wget -qO- http://backend:5000/api/v1/auth/me
```

### 6.6 紧急恢复流程

当系统完全不可用时：

```bash
# 1. 停止所有服务
docker compose down

# 2. 检查磁盘和内存
df -h && free -m

# 3. 清理资源（如果磁盘满）
docker system prune -f

# 4. 重启 Docker 服务
systemctl restart docker

# 5. 重新启动应用
docker compose up -d

# 6. 等待 30 秒后验证
sleep 30 && docker compose ps
```

---

## 七、数据备份与恢复

### 7.1 备份策略

| 备份对象 | 备份方式 | 频率 | 保留周期 | 存储位置 |
|----------|----------|------|----------|----------|
| MySQL 数据库 | mysqldump 全量备份 | 每日 02:00 | 30 天 | /home/taskmanager/backups/ |
| Redis 数据 | AOF 自动持久化 | 实时 | 跟随容器 | Docker Volume |
| 上传附件 | 文件复制 | 每周日 03:00 | 90 天 | /home/taskmanager/backups/ |
| .env 配置 | 文件复制 | 每次修改后 | 永久 | /home/taskmanager/backups/ |
| 监控配置 | 文件复制 | 每周日 04:00 | 30 天 | /home/taskmanager/backups/monitoring/ |

### 7.2 自动备份脚本

```bash
#!/bin/bash
# 保存为 /home/taskmanager/backup.sh
# cron 配置：0 2 * * * /home/taskmanager/backup.sh >> /var/log/taskmanager-backup.log 2>&1

BACKUP_DIR="/home/taskmanager/backups"
DATE=$(date +%Y%m%d_%H%M%S)
KEEP_DAYS=30

mkdir -p $BACKUP_DIR
source /home/taskmanager/.env

# 1. 备份 MySQL
echo "[$(date)] 开始备份 MySQL..."
docker compose exec -T mysql mysqldump \
  -u root -p${MYSQL_ROOT_PASSWORD} \
  --single-transaction --routines --triggers --all-databases \
  > ${BACKUP_DIR}/mysql_${DATE}.sql
gzip ${BACKUP_DIR}/mysql_${DATE}.sql

# 2. 备份上传附件
echo "[$(date)] 开始备份附件..."
tar czf ${BACKUP_DIR}/uploads_${DATE}.tar.gz \
  -C /var/lib/docker/volumes/taskmanager_uploads/_data .

# 3. 备份环境配置
cp /home/taskmanager/.env ${BACKUP_DIR}/env_${DATE}.bak

# 4. 清理过期备份
find ${BACKUP_DIR} -name "mysql_*.sql.gz" -mtime +${KEEP_DAYS} -delete
find ${BACKUP_DIR} -name "uploads_*.tar.gz" -mtime +${KEEP_DAYS} -delete
find ${BACKUP_DIR} -name "env_*.bak" -mtime +90 -delete

echo "[$(date)] 备份完成，目录大小：$(du -sh ${BACKUP_DIR} | cut -f1)"
```

### 7.3 数据恢复

#### 恢复 MySQL

```bash
# 1. 停止后端
docker compose stop backend

# 2. 解压并恢复
gunzip /home/taskmanager/backups/mysql_YYYYMMDD_HHMMSS.sql.gz
docker compose exec -T mysql mysql -u root -p${MYSQL_ROOT_PASSWORD} < /home/taskmanager/backups/mysql_YYYYMMDD_HHMMSS.sql

# 3. 重启后端
docker compose start backend
```

#### 恢复附件

```bash
docker compose stop backend
docker run --rm -v taskmanager_uploads:/data alpine sh -c "rm -rf /data/*"
docker run --rm -v taskmanager_uploads:/data -v /home/taskmanager/backups:/backup alpine \
  tar xzf /backup/uploads_YYYYMMDD_HHMMSS.tar.gz -C /data
docker compose start backend
```

### 7.4 备份验证

```bash
# 每月验证一次备份可用性
ls -lh /home/taskmanager/backups/ | tail -10
zcat /home/taskmanager/backups/mysql_最新日期.sql.gz | tail -5
# 应看到完整的 SQL 导出结尾
```

---

## 八、安全管理规范

### 8.1 密码管理

| 项目 | 要求 |
|------|------|
| SECRET_KEY / JWT_SECRET_KEY | 32位以上随机字符串，`openssl rand -hex 32` 生成 |
| 数据库密码 | 不少于 12 位，含大小写字母+数字+特殊字符 |
| .env 文件权限 | `chmod 600 .env`，禁止提交到 Git |
| 管理员默认密码 | 首次登录后必须修改 |

### 8.2 网络安全

| 项目 | 配置 |
|------|------|
| 业务端口 | 仅开放 80（HTTP），其余端口不暴露公网 |
| MySQL/Redis | 仅容器内部网络可访问，宿主机通过端口映射访问 |
| 防火墙 | `firewall-cmd --add-port=80/tcp --permanent` |
| SSH | 禁止 root 远程登录，使用密钥认证 |

### 8.3 容器安全

- 容器内应用以非 root 用户（appuser）运行
- 只读文件系统挂载（配置文件除外）
- 资源限制防止资源耗尽攻击

---

## 九、版本更新流程

### 9.1 后端更新

```bash
cd /home/taskmanager

# 1. 备份当前配置
cp .env .env.bak

# 2. 上传新代码
# scp -r ./backend root@服务器IP:/home/taskmanager/

# 3. 重新构建并启动
docker compose build backend
docker compose up -d backend

# 4. 检查日志
docker compose logs backend --tail=30

# 5. 如果需要数据库迁移
docker compose exec backend python -c "
from app import create_app, db
app = create_app()
with app.app_context():
    db.create_all()
    print('数据库迁移完成')
"
```

### 9.2 前端更新

```bash
# 1. 上传新代码
# scp -r ./frontend root@服务器IP:/home/taskmanager/

# 2. 重新构建并启动
docker compose build frontend
docker compose up -d frontend

# 3. 验证
curl -s http://localhost/ | head -5
```

### 9.3 回滚

```bash
# 如果更新后出现问题，回滚到上一版本
docker compose down
# 恢复旧代码和配置
cp .env.bak .env
docker compose up -d --build
```

---

## 十、常见问题解决方案

| 问题 | 原因 | 解决方案 |
|------|------|----------|
| 注册时 500 错误 | 数据库未初始化 | 执行数据库初始化命令 |
| 管理员登录后无管理菜单 | 前端角色判断逻辑问题 | 检查 Token 中角色信息 |
| 80 端口被占用 | 宿主机 Nginx 运行中 | `systemctl stop nginx` |
| MySQL 容器不健康 | 健康检查超时 | 调整 start_period 为 60s |
| 后端无法连接 MySQL | DNS 解析失败 | 重启后端容器或重建网络 |
| CPU 100% wa 值高 | 内存不足导致大量 swap | 停止多余服务，配置 Swap |
| 监控服务宕机 | 业务容器抢资源 | 配置 OOMScoreAdjust 和 CPUWeight |
| Grafana 仪表盘报错 | JSON 格式不兼容 | 使用兼容 Grafana 12 的面板格式 |
