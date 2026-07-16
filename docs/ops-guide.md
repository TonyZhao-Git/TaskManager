# TaskManager 运维文档

> 版本：v1.0  
> 更新日期：2026-05-27  
> 适用环境：Linux 云服务器（CentOS / Ubuntu）+ Docker

---

## 目录

- [一、项目概述](#一项目概述)
- [二、环境配置说明](#二环境配置说明)
- [三、部署流程](#三部署流程)
- [四、日常运维操作指南](#四日常运维操作指南)
- [五、监控告警机制](#五监控告警机制)
- [六、故障排查步骤](#六故障排查步骤)
- [七、数据备份与恢复策略](#七数据备份与恢复策略)
- [八、安全管理规范](#八安全管理规范)
- [九、版本更新流程](#九版本更新流程)
- [十、常见问题解决方案](#十常见问题解决方案)

---

## 一、项目概述

### 1.1 系统简介

TaskManager 是基于 Flask + Vue 3 的前后端分离任务管理平台，提供用户认证、任务管理、节点系统、数据统计和管理员后台等功能。系统采用 Docker 容器化部署，包含 4 个核心服务。

### 1.2 服务架构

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
```

### 1.3 服务清单

| 服务 | 容器名 | 镜像 | 端口 | 内存限制 | 重启策略 |
|------|--------|------|------|----------|----------|
| MySQL | taskmanager-mysql | mysql:8.0 | 3306（内部） | 512MB | unless-stopped |
| Redis | taskmanager-redis | redis:7-alpine | 6379（内部） | 192MB | unless-stopped |
| Backend | taskmanager-backend | 自建 | 5000（内部） | 512MB | unless-stopped |
| Frontend | taskmanager-frontend | 自建 | 80 → 80 | 128MB | unless-stopped |

### 1.4 数据卷清单

| 卷名 | 挂载点 | 用途 | 重要级别 |
|------|--------|------|----------|
| mysql_data | /var/lib/mysql | MySQL 数据文件 | **最高** |
| mysql_conf | /etc/mysql/conf.d | MySQL 自定义配置 | 中 |
| redis_data | /data | Redis AOF 持久化 | 高 |
| uploads | /app/uploads | 用户上传附件 | 高 |

---

## 二、环境配置说明

### 2.1 服务器最低配置

| 资源 | 最低要求 | 推荐配置 |
|------|----------|----------|
| CPU | 2 核 | 4 核 |
| 内存 | 4 GB | 8 GB |
| 磁盘 | 40 GB SSD | 100 GB SSD |
| 带宽 | 5 Mbps | 10 Mbps |
| 操作系统 | CentOS 7+ / Ubuntu 20.04+ | CentOS 8 / Ubuntu 22.04 |

### 2.2 软件依赖

| 软件 | 版本要求 | 安装方式 |
|------|----------|----------|
| Docker | 24.0+ | `curl -fsSL https://get.docker.com \| bash` |
| Docker Compose | v2.27+ | 随 Docker 一起安装 |
| Git | 2.30+ | `yum install git -y` |

### 2.3 环境变量配置

环境变量文件位于项目根目录 `.env`，由 `.env.production` 模板复制而来。

```bash
# .env 配置项说明
# ============================================

# ---- 应用密钥 ----
SECRET_KEY=              # Flask 会话加密密钥，必须 32 位以上随机字符串
                         # 生成方式：openssl rand -hex 32
JWT_SECRET_KEY=          # JWT Token 签名密钥，必须 32 位以上随机字符串
                         # 生成方式：openssl rand -hex 32

# ---- MySQL 数据库 ----
MYSQL_ROOT_PASSWORD=     # MySQL root 超级管理员密码
MYSQL_DATABASE=taskmanager  # 数据库名（默认 taskmanager）
MYSQL_USER=taskmanager   # 应用专用数据库用户
MYSQL_PASSWORD=          # 应用专用数据库密码

# ---- Redis ----
REDIS_PASSWORD=          # Redis 认证密码

# ---- Nginx ----
NGINX_PORT=80            # 对外暴露的 HTTP 端口
```

**密钥安全要求：**

- `SECRET_KEY` 和 `JWT_SECRET_KEY` 必须使用随机生成，禁止使用默认值
- 所有密码长度不少于 12 位，包含大小写字母、数字和特殊字符
- `.env` 文件权限设为 `600`：`chmod 600 /home/taskmanager/.env`
- `.env` 文件禁止提交到 Git 仓库

### 2.4 网络配置

Docker Compose 创建自定义桥接网络 `app-network`，子网为 `172.28.0.0/16`。容器间通过服务名互相访问：

| 源 | 目标 | 连接方式 |
|----|------|----------|
| frontend | backend | `http://backend:5000` |
| backend | mysql | `mysql:3306` |
| backend | redis | `redis:6379` |

仅 frontend 的 80 端口映射到宿主机，MySQL 和 Redis 不暴露到公网。

### 2.5 防火墙配置

```bash
# 开放 HTTP 端口
firewall-cmd --add-port=80/tcp --permanent
firewall-cmd --reload

# 验证规则
firewall-cmd --list-ports

# 如果需要 HTTPS（推荐）
firewall-cmd --add-port=443/tcp --permanent
firewall-cmd --reload
```

---

## 三、部署流程

### 3.1 首次部署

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

# 4. 生成随机密钥并填入 .env
echo "SECRET_KEY=$(openssl rand -hex 32)"
echo "JWT_SECRET_KEY=$(openssl rand -hex 32)"

# 5. 停止可能占用 80 端口的服务
systemctl stop nginx httpd 2>/dev/null

# 6. 构建并启动所有服务
docker compose up -d --build

# 7. 等待 MySQL 就绪（约 30 秒）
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

# 9. 验证部署
docker compose ps
curl -s http://localhost/ | head -5

# 10. 修改默认管理员密码（登录后在个人设置中修改）
```

### 3.2 部署验证清单

| 检查项 | 命令 | 预期结果 |
|--------|------|----------|
| 所有容器运行 | `docker compose ps` | 4 个容器均为 Up |
| MySQL 可连接 | `docker compose exec mysql mysqladmin ping -h localhost -u root -p密码` | mysqld is alive |
| Redis 可连接 | `docker compose exec redis redis-cli -a 密码 ping` | PONG |
| 后端 API 响应 | `curl http://localhost/api/v1/auth/me` | 返回 JSON |
| 前端页面加载 | `curl -s http://localhost/ \| head -5` | 返回 HTML |
| 健康检查通过 | `docker compose ps` | healthy 状态 |

---

## 四、日常运维操作指南

### 4.1 服务管理

```bash
# 查看所有服务状态
docker compose ps

# 启动所有服务
docker compose up -d

# 停止所有服务
docker compose down

# 重启单个服务
docker compose restart backend
docker compose restart mysql
docker compose restart redis
docker compose restart frontend

# 查看服务日志
docker compose logs backend --tail=100 -f
docker compose logs mysql --tail=100 -f
docker compose logs redis --tail=50 -f
docker compose logs frontend --tail=50 -f

# 查看所有服务日志
docker compose logs --tail=50
```

### 4.2 容器资源监控

```bash
# 实时查看容器资源占用
docker stats --no-stream

# 查看特定容器资源
docker stats taskmanager-backend --no-stream

# 输出示例：
# NAME                  CPU%   MEM USAGE / LIMIT   MEM%   NET I/O
# taskmanager-backend   0.5%   150MiB / 512MiB     29%    5.2kB / 3.1kB
# taskmanager-mysql     2.1%   380MiB / 512MiB     74%    12kB / 8.5kB
# taskmanager-redis     0.1%   45MiB / 192MiB      23%    2.1kB / 1.8kB
# taskmanager-frontend  0.0%   12MiB / 128MiB      9%     8.3kB / 15kB
```

### 4.3 磁盘空间管理

```bash
# 查看磁盘使用
df -h

# 查看 Docker 磁盘占用
docker system df

# 查看 Docker 卷占用
docker volume ls
docker system df -v

# 清理无用资源（谨慎操作）
docker system prune -f              # 清理停止的容器、未使用的网络、悬挂镜像
docker system prune -a --volumes -f # 清理所有未使用资源（包括卷，会删除数据！）

# 安全清理（仅清理构建缓存和悬挂镜像）
docker builder prune -f
docker image prune -f
```

### 4.4 数据库日常操作

```bash
# 进入 MySQL 命令行
docker compose exec mysql mysql -u taskmanager -p密码 taskmanager

# 查看数据库表
docker compose exec mysql mysql -u taskmanager -p密码 -e "SHOW TABLES;" taskmanager

# 查看用户数量
docker compose exec mysql mysql -u taskmanager -p密码 -e "SELECT COUNT(*) FROM users;" taskmanager

# 查看任务数量
docker compose exec mysql mysql -u taskmanager -p密码 -e "SELECT COUNT(*) FROM tasks;" taskmanager

# 查看慢查询
docker compose exec mysql mysql -u root -p密码 -e "SELECT * FROM mysql.slow_log ORDER BY start_time DESC LIMIT 10;"

# 查看 MySQL 状态
docker compose exec mysql mysql -u root -p密码 -e "SHOW STATUS LIKE 'Threads_connected';"
docker compose exec mysql mysql -u root -p密码 -e "SHOW STATUS LIKE 'Innodb_row_lock%';"
```

### 4.5 Redis 日常操作

```bash
# 进入 Redis 命令行
docker compose exec redis redis-cli -a 密码

# 查看内存使用
docker compose exec redis redis-cli -a 密码 INFO memory

# 查看连接数
docker compose exec redis redis-cli -a 密码 INFO clients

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

# 查看 MySQL 错误日志
docker compose logs mysql | grep -i "error" | tail -30

# 配置 Docker 日志轮转（防止日志占满磁盘）
# 创建或编辑 /etc/docker/daemon.json
cat > /etc/docker/daemon.json << 'EOF'
{
  "log-driver": "json-file",
  "log-opts": {
    "max-size": "50m",
    "max-file": "3"
  }
}
EOF
# 重启 Docker 生效
systemctl restart docker
```

---

## 五、监控告警机制

### 5.1 健康检查

系统内置 4 层健康检查，自动检测服务异常：

| 服务 | 检查方式 | 间隔 | 超时 | 重试 | 启动等待 |
|------|----------|------|------|------|----------|
| MySQL | `mysqladmin ping` | 10s | 5s | 5 次 | 30s |
| Redis | `redis-cli ping` | 10s | 3s | 3 次 | — |
| Backend | HTTP GET `/api/v1/auth/me` | 30s | 5s | 3 次 | 10s |
| Frontend | `wget spider http://localhost/` | 30s | 3s | 3 次 | 5s |

查看健康状态：

```bash
docker compose ps  # 查看 STATUS 列是否显示 healthy
```

### 5.2 关键监控指标

| 指标 | 告警阈值 | 检查命令 |
|------|----------|----------|
| 容器内存使用率 | > 85% | `docker stats --no-stream` |
| 磁盘使用率 | > 85% | `df -h` |
| MySQL 连接数 | > 150（上限 200） | `SHOW STATUS LIKE 'Threads_connected'` |
| MySQL 慢查询 | > 10 次/分钟 | 检查 `mysql.slow_log` |
| Redis 内存使用 | > 100MB（上限 128MB） | `INFO memory` |
| 后端 API 响应时间 | > 5s | 检查 Gunicorn access log |
| 容器重启次数 | > 3 次/小时 | `docker inspect --format='{{.RestartCount}}' 容器名` |

### 5.3 手动巡检脚本

```bash
#!/bin/bash
# 保存为 /home/taskmanager/healthcheck.sh
# 建议通过 cron 每 5 分钟执行一次

cd /home/taskmanager

# 检查容器状态
UNHEALTHY=$(docker compose ps --format json | python3 -c "
import sys, json
for line in sys.stdin:
    d = json.loads(line)
    if d.get('Health') not in ('healthy', None) or d.get('Status') == 'exited':
        print(d['Name'], d.get('Health', d['Status']))
" 2>/dev/null)

if [ -n "$UNHEALTHY" ]; then
    echo "[$(date)] 告警：异常容器 - $UNHEALTHY"
    # 可在此添加邮件/钉钉/企微通知
fi

# 检查磁盘
DISK_USAGE=$(df -h / | awk 'NR==2{print $5}' | sed 's/%//')
if [ "$DISK_USAGE" -gt 85 ]; then
    echo "[$(date)] 告警：磁盘使用率 ${DISK_USAGE}%"
fi

# 检查内存
MEM_AVAIL=$(free -m | awk 'NR==2{print $7}')
if [ "$MEM_AVAIL" -lt 500 ]; then
    echo "[$(date)] 告警：可用内存仅 ${MEM_AVAIL}MB"
fi
```

设置定时任务：

```bash
chmod +x /home/taskmanager/healthcheck.sh
crontab -e
# 添加以下行：
# */5 * * * * /home/taskmanager/healthcheck.sh >> /var/log/taskmanager-health.log 2>&1
```

---

## 六、故障排查步骤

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

### 6.2 常见故障场景

#### 场景一：容器无法启动

```bash
# 症状：docker compose ps 显示容器 Exit 或 Restarting

# 排查步骤：
# 1. 查看容器退出日志
docker compose logs <service> --tail=50

# 2. 查看容器退出码
docker inspect --format='{{.State.ExitCode}}' taskmanager-<service>
# 退出码含义：
#   0  - 正常退出
#   1  - 应用错误
#   137 - OOM Killed（内存不足）
#   139 - Segfault
#   143 - SIGTERM

# 3. 如果是 OOM（内存不足），增加内存限制
# 编辑 docker-compose.yml 中 deploy.resources.limits.memory

# 4. 强制重建容器
docker compose up -d --force-recreate <service>
```

#### 场景二：后端 500 错误

```bash
# 症状：API 返回 500 Internal Server Error

# 排查步骤：
# 1. 查看后端错误日志
docker compose logs backend | grep -A 10 "Traceback\|Error" | tail -50

# 2. 常见原因：
#    - 数据库连接失败 → 检查 MySQL 容器状态
#    - 模型字段变更未迁移 → 执行数据库初始化
#    - 环境变量缺失 → 检查 .env 文件

# 3. 测试数据库连接
docker compose exec backend python -c "
import pymysql
conn = pymysql.connect(host='mysql', port=3306, user='taskmanager',
                       password='<YOUR_MYSQL_PASSWORD>', database='taskmanager')
print('连接成功')
conn.close()
"

# 4. 如果数据库表缺失，重新初始化
docker compose exec backend python -c "
from app import create_app, db
app = create_app()
with app.app_context():
    db.create_all()
    print('表已创建')
"
```

#### 场景三：MySQL 连接失败

```bash
# 症状：Can't connect to MySQL server / Access denied

# 排查步骤：
# 1. 检查 MySQL 容器状态
docker compose ps mysql

# 2. 检查 MySQL 日志
docker compose logs mysql --tail=30

# 3. 如果 MySQL 频繁重启（健康检查失败）
#    临时移除健康检查依赖：
#    编辑 docker-compose.yml，将 backend 的 depends_on 中
#    condition: service_healthy 改为 condition: service_started

# 4. 如果密码错误（数据卷中密码与 .env 不一致）
docker compose exec mysql mysql -u root -p旧密码 -e "
ALTER USER 'taskmanager'@'%' IDENTIFIED BY '新密码';
FLUSH PRIVILEGES;
"

# 5. 如果数据卷损坏，需要重建（会丢失数据！）
docker compose down
docker volume rm taskmanager_mysql_data
docker compose up -d
```

#### 场景四：前端页面无法访问

```bash
# 症状：浏览器无法打开页面或 502 Bad Gateway

# 排查步骤：
# 1. 检查 80 端口是否被占用
ss -tlnp | grep :80

# 2. 如果被宿主机 Nginx/Apache 占用
systemctl stop nginx httpd 2>/dev/null

# 3. 检查前端容器状态
docker compose ps frontend

# 4. 检查 Nginx 配置
docker compose exec frontend nginx -t

# 5. 检查后端是否可达
docker compose exec frontend wget -qO- http://backend:5000/api/v1/auth/me

# 6. 重启前端
docker compose restart frontend
```

#### 场景五：Redis 连接失败

```bash
# 症状：后端日志显示 Redis 连接错误

# 排查步骤：
# 1. 检查 Redis 状态
docker compose exec redis redis-cli -a 密码 ping

# 2. 如果无响应，重启 Redis
docker compose restart redis

# 3. 检查后端 Redis 配置
docker compose exec backend env | grep CACHE_REDIS_URL
```

### 6.3 紧急恢复流程

当系统完全不可用时，按以下顺序恢复：

```bash
# 1. 停止所有服务
docker compose down

# 2. 检查磁盘和内存
df -h
free -m

# 3. 清理资源（如果磁盘满）
docker system prune -f

# 4. 重启 Docker 服务
systemctl restart docker

# 5. 重新启动应用
docker compose up -d

# 6. 等待 30 秒后验证
sleep 30
docker compose ps
curl -s http://localhost/ | head -5
```

---

## 七、数据备份与恢复策略

### 7.1 备份策略

| 备份对象 | 备份方式 | 频率 | 保留周期 | 存储位置 |
|----------|----------|------|----------|----------|
| MySQL 数据库 | mysqldump 全量备份 | 每日 02:00 | 30 天 | /home/taskmanager/backups/ |
| Redis 数据 | AOF 自动持久化 | 实时 | 跟随容器 | Docker Volume |
| 上传附件 | 文件复制 | 每周日 03:00 | 90 天 | /home/taskmanager/backups/ |
| .env 配置 | 文件复制 | 每次修改后 | 永久 | /home/taskmanager/backups/ |

### 7.2 自动备份脚本

```bash
#!/bin/bash
# 保存为 /home/taskmanager/backup.sh
# 通过 cron 每日 02:00 执行：0 2 * * * /home/taskmanager/backup.sh

BACKUP_DIR="/home/taskmanager/backups"
DATE=$(date +%Y%m%d_%H%M%S)
KEEP_DAYS=30

# 创建备份目录
mkdir -p $BACKUP_DIR

# 从 .env 读取密码
source /home/taskmanager/.env

# 1. 备份 MySQL
echo "[$(date)] 开始备份 MySQL..."
docker compose exec -T mysql mysqldump \
  -u root -p${MYSQL_ROOT_PASSWORD} \
  --single-transaction \
  --routines \
  --triggers \
  --all-databases \
  > ${BACKUP_DIR}/mysql_${DATE}.sql

# 压缩备份
gzip ${BACKUP_DIR}/mysql_${DATE}.sql
echo "[$(date)] MySQL 备份完成：mysql_${DATE}.sql.gz"

# 2. 备份上传附件
echo "[$(date)] 开始备份附件..."
tar czf ${BACKUP_DIR}/uploads_${DATE}.tar.gz \
  -C /var/lib/docker/volumes/taskmanager_uploads/_data .
echo "[$(date)] 附件备份完成：uploads_${DATE}.tar.gz"

# 3. 备份环境配置
cp /home/taskmanager/.env ${BACKUP_DIR}/env_${DATE}.bak

# 4. 清理过期备份
find ${BACKUP_DIR} -name "mysql_*.sql.gz" -mtime +${KEEP_DAYS} -delete
find ${BACKUP_DIR} -name "uploads_*.tar.gz" -mtime +${KEEP_DAYS} -delete
find ${BACKUP_DIR} -name "env_*.bak" -mtime +90 -delete

echo "[$(date)] 备份全部完成"

# 计算备份大小
echo "备份目录总大小：$(du -sh ${BACKUP_DIR} | cut -f1)"
```

设置定时任务：

```bash
chmod +x /home/taskmanager/backup.sh
crontab -e
# 添加：0 2 * * * /home/taskmanager/backup.sh >> /var/log/taskmanager-backup.log 2>&1
```

### 7.3 数据恢复

#### 恢复 MySQL 数据库

```bash
# 1. 停止后端服务（避免数据冲突）
docker compose stop backend

# 2. 解压备份文件
gunzip /home/taskmanager/backups/mysql_20260527_020000.sql.gz

# 3. 恢复数据
docker compose exec -T mysql mysql -u root -p${MYSQL_ROOT_PASSWORD} < /home/taskmanager/backups/mysql_20260527_020000.sql

# 4. 重启后端
docker compose start backend

# 5. 验证数据
docker compose exec mysql mysql -u taskmanager -p密码 -e "SELECT COUNT(*) FROM users;" taskmanager
```

#### 恢复上传附件

```bash
# 1. 停止后端服务
docker compose stop backend

# 2. 清空当前附件目录
docker run --rm -v taskmanager_uploads:/data alpine sh -c "rm -rf /data/*"

# 3. 恢复附件
docker run --rm -v taskmanager_uploads:/data -v /home/taskmanager/backups:/backup alpine \
  tar xzf /backup/uploads_20260527_030000.tar.gz -C /data

# 4. 重启后端
docker compose start backend
```

#### 恢复环境配置

```bash
cp /home/taskmanager/backups/env_20260527.bak /home/taskmanager/.env
docker compose down
docker compose up -d
```

### 7.4 备份验证

```bash
# 每月验证一次备份可用性
# 1. 检查备份文件是否存在
ls -lh /home/taskmanager/backups/ | tail -10

# 2. 检查 SQL 备份完整性
zcat /home/taskmanager/backups/mysql_最新日期.sql.gz | tail -5
# 应该看到：Dump completed on ...

# 3. 在临时容器中测试恢复
docker run --rm -v taskmanager_mysql_data:/var/lib/mysql \
  -v /home/taskmanager/backups:/backup mysql:8.0 \
  sh -c "zcat /backup/mysql_最新日期.sql.gz | mysql -u root -p密码 && echo '恢复测试成功'"
```

---

## 八、安全管理规范

### 8.1 密码管理

| 规则 | 要求 |
|------|------|
| 密码长度 | 不少于 12 位 |
| 复杂度 | 包含大小写字母、数字、特殊字符 |
| 轮换周期 | 每 90 天更换一次 |
| 存储 | 仅存储在 `.env` 文件中，权限 `600` |
| 传输 | 禁止通过即时通讯工具发送密码 |

**修改密码操作：**

```bash
# 修改 MySQL 应用用户密码
docker compose exec mysql mysql -u root -p旧root密码 -e "
ALTER USER 'taskmanager'@'%' IDENTIFIED BY '新密码';
FLUSH PRIVILEGES;
"
# 同步修改 .env 中的 MYSQL_PASSWORD
vi /home/taskmanager/.env
# 重启后端
docker compose restart backend

# 修改 Redis 密码
# 1. 修改 .env 中的 REDIS_PASSWORD
vi /home/taskmanager/.env
# 2. 重建 Redis 容器
docker compose up -d --force-recreate redis
# 3. 重启后端（更新连接字符串）
docker compose restart backend

# 修改 JWT 密钥（会使所有已登录用户 Token 失效）
# 1. 修改 .env 中的 SECRET_KEY 和 JWT_SECRET_KEY
vi /home/taskmanager/.env
# 2. 重启后端
docker compose restart backend
```

### 8.2 访问控制

```bash
# 1. 禁止 root SSH 登录（推荐）
vi /etc/ssh/sshd_config
# 设置：PermitRootLogin no
systemctl restart sshd

# 2. 使用 SSH 密钥登录
ssh-keygen -t ed25519
ssh-copy-id 用户名@服务器IP

# 3. 限制 Docker 访问权限
# 仅允许特定用户组操作 Docker
usermod -aG docker 运维用户名

# 4. MySQL 不暴露公网（已配置）
# docker-compose.yml 中 MySQL 的 ports 已注释
```

### 8.3 安全审计

```bash
# 查看管理员操作日志（系统内置功能）
# 登录系统 → 系统管理 → 操作日志

# 查看数据库层面操作记录
docker compose exec mysql mysql -u root -p密码 -e "
SELECT * FROM operation_logs ORDER BY created_at DESC LIMIT 20;
" taskmanager

# 检查异常登录
docker compose logs backend | grep "POST /api/v1/auth/login" | grep "401\|403" | tail -20

# 检查容器被修改
docker compose ps --format "table {{.Name}}\t{{.Image}}\t{{.Status}}"
```

### 8.4 SSL/HTTPS 配置（推荐）

```bash
# 1. 安装 Certbot
yum install -y certbot python3-certbot-nginx

# 2. 停止前端容器（释放 80 端口）
docker compose stop frontend

# 3. 获取证书（替换域名）
certbot certonly --standalone -d your-domain.com

# 4. 证书路径
# 证书：/etc/letsencrypt/live/your-domain.com/fullchain.pem
# 私钥：/etc/letsencrypt/live/your-domain.com/privkey.pem

# 5. 修改 frontend/nginx.conf，添加 SSL 配置
# 在 server 块中添加：
#   listen 443 ssl;
#   ssl_certificate /etc/nginx/ssl/fullchain.pem;
#   ssl_certificate_key /etc/nginx/ssl/privkey.pem;

# 6. 挂载证书到容器（修改 docker-compose.yml）
# frontend 服务添加 volumes：
#   - /etc/letsencrypt/live/your-domain.com:/etc/nginx/ssl:ro

# 7. 设置自动续期
echo "0 3 * * * certbot renew --quiet && docker compose restart frontend" | crontab -

# 8. 重启前端
docker compose up -d --force-recreate frontend
```

---

## 九、版本更新流程

### 9.1 更新前准备

```bash
# 1. 备份当前版本数据
/home/taskmanager/backup.sh

# 2. 记录当前版本信息
docker compose images > /home/taskmanager/backups/version_$(date +%Y%m%d).txt
docker compose ps > /home/taskmanager/backups/status_$(date +%Y%m%d).txt

# 3. 通知用户系统即将维护
```

### 9.2 代码更新

```bash
cd /home/taskmanager

# 方式一：Git 拉取（如果使用 Git 管理）
git pull origin main

# 方式二：重新上传（如果使用 scp）
# 在本地 Windows 执行：
# scp -r ./backend root@服务器IP:/home/taskmanager/
# scp -r ./frontend root@服务器IP:/home/taskmanager/
```

### 9.3 重建部署

```bash
# 1. 停止服务
docker compose down

# 2. 重新构建镜像（代码变更后必须重建）
docker compose build --no-cache

# 3. 启动服务
docker compose up -d

# 4. 如果有数据库变更，执行迁移
docker compose exec backend python -c "
from app import create_app, db
app = create_app()
with app.app_context():
    db.create_all()
    print('数据库迁移完成')
"

# 5. 验证部署
docker compose ps
curl -s http://localhost/ | head -5
```

### 9.4 回滚操作

```bash
# 如果更新失败，回滚到上一版本

# 1. 停止当前服务
docker compose down

# 2. 切换到上一版本代码
git checkout v1.0.0  # 或重新上传旧版本代码

# 3. 重新构建
docker compose build --no-cache
docker compose up -d

# 4. 如果数据库也被修改，恢复备份
gunzip /home/taskmanager/backups/mysql_备份日期.sql.gz
docker compose exec -T mysql mysql -u root -p密码 < /home/taskmanager/backups/mysql_备份日期.sql
```

### 9.5 版本号管理规范

| 版本类型 | 格式 | 示例 | 说明 |
|----------|------|------|------|
| 主版本 | v{major} | v1, v2 | 架构重大变更 |
| 次版本 | v{major}.{minor} | v1.1, v1.2 | 新增功能 |
| 修订版 | v{major}.{minor}.{patch} | v1.1.1, v1.1.2 | Bug 修复 |

---

## 十、常见问题解决方案

### Q1：容器启动后立即退出

**原因**：配置错误或资源不足

```bash
# 查看退出原因
docker compose logs <service> --tail=50

# 常见退出码：
# 137 → OOM Killed，增加内存限制
# 1   → 应用错误，检查配置
# 139 → 段错误，检查依赖版本
```

### Q2：MySQL 健康检查一直失败

**原因**：健康检查命令中密码变量未正确展开

**解决方案**：

```bash
# 方案一：修改 docker-compose.yml 中的 healthcheck
# 将 test 改为：
test: ["CMD-SHELL", "mysqladmin ping -h localhost || exit 1"]

# 方案二：暂时移除健康检查依赖
# 将 backend 的 depends_on 中 mysql 的 condition 改为 service_started
```

### Q3：磁盘空间不足

```bash
# 1. 查看磁盘占用
df -h
du -sh /var/lib/docker/*

# 2. 清理 Docker 资源
docker system prune -f

# 3. 清理旧备份
find /home/taskmanager/backups -mtime +30 -delete

# 4. 清理 Docker 日志
truncate -s 0 /var/lib/docker/containers/*/*-json.log
```

### Q4：前端页面空白

```bash
# 1. 检查 Nginx 是否正常
docker compose exec frontend nginx -t

# 2. 检查静态文件是否存在
docker compose exec frontend ls /usr/share/nginx/html/

# 3. 重建前端
docker compose up -d --build --force-recreate frontend
```

### Q5：API 请求超时

```bash
# 1. 检查后端是否正常
docker compose logs backend --tail=20

# 2. 检查 MySQL 连接数
docker compose exec mysql mysql -u root -p密码 -e "SHOW PROCESSLIST;"

# 3. 检查 Gunicorn worker 状态
docker compose exec backend ps aux | grep gunicorn

# 4. 如果 worker 全部繁忙，增加 worker 数量
# 编辑 backend/Dockerfile 中的 --workers 参数
```

### Q6：注册/登录返回 500 错误

```bash
# 1. 查看后端错误日志
docker compose logs backend | grep -A 5 "Traceback" | tail -30

# 2. 常见原因：数据库表未创建
docker compose exec backend python -c "
from app import create_app, db
app = create_app()
with app.app_context():
    db.create_all()
    print('表已创建')
"

# 3. 常见原因：角色表为空
docker compose exec backend python -c "
from app import create_app, db
from app.models.user import Role
app = create_app()
with app.app_context():
    if not Role.query.filter_by(name='admin').first():
        db.session.add(Role(name='admin', description='管理员'))
    if not Role.query.filter_by(name='user').first():
        db.session.add(Role(name='user', description='普通用户'))
    db.session.commit()
    print('角色已创建')
"
```

### Q7：Docker Compose 警告 "version is obsolete"

**原因**：Docker Compose v2 不再需要 `version` 字段

**解决方案**：删除 `docker-compose.yml` 第一行 `version: '3.8'`

### Q8：上传文件失败

```bash
# 1. 检查上传目录权限
docker compose exec backend ls -la /app/uploads/

# 2. 检查 Nginx 上传限制
# nginx.conf 中 client_max_body_size 16M

# 3. 检查后端上传限制
# config.py 中 MAX_CONTENT_LENGTH = 16 * 1024 * 1024

# 4. 检查 uploads 卷挂载
docker volume inspect taskmanager_uploads
```

### Q9：管理员登录后看不到管理菜单

```bash
# 1. 检查用户角色
docker compose exec mysql mysql -u taskmanager -p密码 -e "
SELECT u.username, r.name as role FROM users u
JOIN user_roles ur ON u.id = ur.user_id
JOIN roles r ON ur.role_id = r.id
WHERE u.username = 'admin';
" taskmanager

# 2. 如果没有 admin 角色，重新分配
docker compose exec backend python -c "
from app import create_app, db
from app.models.user import User, Role
app = create_app()
with app.app_context():
    admin = User.query.filter_by(username='admin').first()
    admin_role = Role.query.filter_by(name='admin').first()
    if admin and admin_role and admin_role not in admin.roles:
        admin.roles.append(admin_role)
        db.session.commit()
        print('已分配管理员角色')
    else:
        print('角色正常')
"
```

### Q10：服务器重启后服务未自动恢复

```bash
# 1. 检查 Docker 服务是否开机自启
systemctl is-enabled docker
# 如果未启用：
systemctl enable docker

# 2. 检查容器重启策略
docker inspect --format='{{.HostConfig.RestartPolicy.Name}}' taskmanager-backend
# 应该返回 "unless-stopped"

# 3. 手动启动所有服务
cd /home/taskmanager && docker compose up -d
```

---

## 附录

### A. 常用命令速查表

| 操作 | 命令 |
|------|------|
| 查看服务状态 | `docker compose ps` |
| 查看实时日志 | `docker compose logs -f --tail=50` |
| 重启单个服务 | `docker compose restart backend` |
| 进入容器 | `docker compose exec backend /bin/sh` |
| 重建并启动 | `docker compose up -d --build` |
| 完全重建 | `docker compose down && docker compose up -d --build` |
| 查看资源占用 | `docker stats --no-stream` |
| 备份数据库 | `docker compose exec -T mysql mysqldump -u root -p密码 --all-databases > backup.sql` |
| 恢复数据库 | `docker compose exec -T mysql mysql -u root -p密码 < backup.sql` |

### B. 关键文件路径

| 文件 | 服务器路径 | 用途 |
|------|-----------|------|
| 环境变量 | `/home/taskmanager/.env` | 所有密码和密钥 |
| Docker 编排 | `/home/taskmanager/docker-compose.yml` | 容器配置 |
| 备份目录 | `/home/taskmanager/backups/` | 数据库和附件备份 |
| 巡检脚本 | `/home/taskmanager/healthcheck.sh` | 自动健康检查 |
| 备份脚本 | `/home/taskmanager/backup.sh` | 自动数据备份 |
| Docker 日志 | `/var/lib/docker/containers/*/` | 容器运行日志 |
| SSL 证书 | `/etc/letsencrypt/live/域名/` | HTTPS 证书 |

### C. 紧急联系人模板

| 角色 | 姓名 | 联系方式 | 负责范围 |
|------|------|----------|----------|
| 运维负责人 | — | — | 服务器、Docker、网络 |
| 后端开发 | — | — | API、数据库、业务逻辑 |
| 前端开发 | — | — | 页面、交互、Nginx |
| 安全负责人 | — | — | 密码、证书、审计 |

---

*本文档由项目团队维护，如有变更请及时更新。最后更新：2026-05-27*