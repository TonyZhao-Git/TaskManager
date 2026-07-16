# Windows 项目部署到 Linux 云服务器指南

## 概述

本指南详细介绍如何将在 Windows 环境下开发的 TaskManager 项目部署到 Linux 云服务器。涵盖环境准备、项目迁移、依赖安装、配置调整、服务部署、安全设置、性能优化及验证测试等完整流程。

---

## 一、环境准备

### 1.1 云服务器选择

| 服务商 | 推荐配置 | 适用场景 |
|--------|----------|----------|
| 阿里云 ECS | 2核4G，CentOS 7/8 | 中小型应用 |
| 腾讯云 CVM | 2核4G，CentOS 7/8 | 中小型应用 |
| AWS EC2 | t3.small，Amazon Linux 2 | 中大型应用 |

### 1.2 系统初始化

```bash
# 登录服务器（替换为你的IP）
ssh root@your-server-ip

# 更新系统
yum update -y

# 安装基础工具
yum install -y wget curl git unzip tar

# 配置时区
timedatectl set-timezone Asia/Shanghai
timedatectl status

# 创建项目用户（安全考虑，禁止root运行应用）
useradd -m taskmanager
passwd taskmanager
usermod -aG wheel taskmanager

# 切换到项目用户
su - taskmanager
```

### 1.3 安装 Docker（推荐容器化部署）

```bash
# 卸载旧版本
sudo yum remove -y docker docker-client docker-client-latest docker-common \
                  docker-latest docker-latest-logrotate docker-logrotate docker-engine

# 设置仓库
sudo yum install -y yum-utils device-mapper-persistent-data lvm2
sudo yum-config-manager --add-repo https://download.docker.com/linux/centos/docker-ce.repo

# 安装 Docker
sudo yum install -y docker-ce docker-ce-cli containerd.io docker-compose-plugin

# 启动并开机自启
sudo systemctl start docker
sudo systemctl enable docker

# 添加用户到 docker 组
sudo usermod -aG docker $USER
```

---

## 二、项目迁移

### 2.1 使用 Git 迁移（推荐）

```bash
# 克隆项目（替换为你的仓库地址）
git clone https://github.com/your-username/taskmanager.git
cd taskmanager

# 切换到生产分支
git checkout main
```

### 2.2 使用压缩包迁移

```bash
# 在 Windows 上打包
# 打开 PowerShell
cd F:\work_zt\trae_project\taskmanager
Compress-Archive -Path . -DestinationPath taskmanager.zip

# 上传到服务器（使用 scp）
# 在 Windows PowerShell 中执行
scp taskmanager.zip taskmanager@your-server-ip:/home/taskmanager/

# 在服务器上解压
unzip taskmanager.zip
cd taskmanager
```

### 2.3 注意事项

| Windows 特性 | Linux 兼容性 | 解决方案 |
|--------------|--------------|----------|
| 文件名大小写不敏感 | 大小写敏感 | 确保代码中引用路径正确（Python/Vue 代码通常不敏感） |
| 换行符 CRLF | LF | `git config --global core.autocrlf input` |
| 文件权限 | 严格权限控制 | 使用 `chmod` 设置正确权限 |

---

## 三、依赖安装

### 3.1 前端依赖

```bash
cd frontend

# 安装 Node.js 18+
curl -fsSL https://rpm.nodesource.com/setup_18.x | sudo bash -
sudo yum install -y nodejs

# 验证安装
node --version
npm --version

# 安装依赖（使用 ci 保证一致性）
npm ci

# 构建生产版本
npm run build
```

### 3.2 后端依赖

```bash
cd ../backend

# 安装 Python 3.11
sudo yum install -y python3.11 python3.11-devel python3.11-pip

# 验证安装
python3.11 --version
pip3.11 --version

# 创建虚拟环境
python3.11 -m venv .venv
source .venv/bin/activate

# 安装依赖
pip install -r requirements.txt
```

---

## 四、配置调整

### 4.1 环境变量配置

```bash
# 创建生产环境配置
cp .env.production .env

# 编辑配置文件（使用 nano 或 vim）
nano .env
```

配置内容参考：

```env
# 应用密钥（必须修改！）
SECRET_KEY=your-32-character-secret-key-here
JWT_SECRET_KEY=your-32-character-jwt-secret-here

# MySQL 数据库（如果使用外部数据库）
MYSQL_ROOT_PASSWORD=your-mysql-root-password
MYSQL_DATABASE=taskmanager
MYSQL_USER=taskmanager
MYSQL_PASSWORD=your-mysql-user-password

# Redis（如果使用外部缓存）
REDIS_PASSWORD=your-redis-password

# Nginx 端口
NGINX_PORT=80
```

### 4.2 数据库配置

#### 方案 A：使用 Docker 内置 MySQL（推荐）

```bash
# 启动所有服务
docker-compose --env-file .env up -d

# 等待数据库启动后初始化
sleep 30
docker-compose exec backend python -m flask init-db
docker-compose exec backend python -m flask create-admin
```

#### 方案 B：使用外部 MySQL

```bash
# 安装 MySQL 8
sudo yum install -y mysql-community-server

# 启动并开机自启
sudo systemctl start mysqld
sudo systemctl enable mysqld

# 初始化数据库
mysql -u root -p
```

```sql
CREATE DATABASE taskmanager CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER 'taskmanager'@'localhost' IDENTIFIED BY 'your-password';
GRANT ALL PRIVILEGES ON taskmanager.* TO 'taskmanager'@'localhost';
FLUSH PRIVILEGES;
EXIT;
```

---

## 五、服务部署

### 5.1 Docker Compose 部署（推荐）

```bash
# 确保在项目根目录
cd ~/taskmanager

# 后台启动所有服务
docker-compose --env-file .env up -d

# 查看服务状态
docker-compose ps

# 查看日志
docker-compose logs -f
```

### 5.2 传统部署（不推荐）

#### 后端服务

```bash
cd ~/taskmanager/backend
source .venv/bin/activate

# 使用 Gunicorn 启动
gunicorn --bind 0.0.0.0:5000 --workers 4 --threads 2 --timeout 120 run:app
```

#### 前端服务（Nginx）

```bash
# 安装 Nginx
sudo yum install -y nginx

# 复制构建产物
sudo mkdir -p /usr/share/nginx/html/taskmanager
sudo cp -r ~/taskmanager/frontend/dist/* /usr/share/nginx/html/taskmanager/

# 配置 Nginx
sudo nano /etc/nginx/conf.d/taskmanager.conf
```

```nginx
server {
    listen 80;
    server_name your-domain.com;

    root /usr/share/nginx/html/taskmanager;
    index index.html;

    location / {
        try_files $uri $uri/ /index.html;
    }

    location /api/ {
        proxy_pass http://127.0.0.1:5000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

```bash
# 启动 Nginx
sudo systemctl start nginx
sudo systemctl enable nginx
```

---

## 六、安全设置

### 6.1 防火墙配置

```bash
# 查看防火墙状态
sudo firewall-cmd --state

# 允许必要端口
sudo firewall-cmd --add-port=80/tcp --permanent
sudo firewall-cmd --add-port=443/tcp --permanent
sudo firewall-cmd --add-port=3306/tcp --permanent  # 如果需要外部访问数据库

# 重新加载配置
sudo firewall-cmd --reload

# 查看已开放端口
sudo firewall-cmd --list-all
```

### 6.2 SSL/TLS 配置（Let's Encrypt）

```bash
# 安装 Certbot
sudo yum install -y certbot python3-certbot-nginx

# 获取证书
sudo certbot --nginx -d your-domain.com

# 自动续期测试
sudo certbot renew --dry-run
```

### 6.3 安全加固建议

| 措施 | 说明 |
|------|------|
| 禁用 root 远程登录 | 修改 `/etc/ssh/sshd_config`，设置 `PermitRootLogin no` |
| 使用密钥登录 | 生成 SSH 密钥对，禁用密码登录 |
| 定期更新系统 | 启用自动更新或定期执行 `yum update -y` |
| 限制服务端口 | 只开放必要端口，数据库端口仅允许内网访问 |

---

## 七、性能优化

### 7.1 后端优化

```bash
# Gunicorn 配置（增加 worker 数量）
# 根据 CPU 核心数设置，通常为 2*CPU_CORES + 1
gunicorn --bind 0.0.0.0:5000 --workers 5 --threads 4 --timeout 120 run:app
```

### 7.2 Nginx 优化

```nginx
# /etc/nginx/nginx.conf

user nginx;
worker_processes auto;
worker_rlimit_nofile 65535;

events {
    worker_connections 1024;
    use epoll;
    multi_accept on;
}

http {
    sendfile on;
    tcp_nopush on;
    tcp_nodelay on;
    keepalive_timeout 65;
    types_hash_max_size 2048;
    
    gzip on;
    gzip_types text/plain text/css application/json application/javascript;
}
```

### 7.3 MySQL 优化

```ini
# /etc/my.cnf.d/taskmanager.cnf

[mysqld]
max_connections = 200
innodb_buffer_pool_size = 512M
innodb_log_file_size = 128M
query_cache_type = 0
query_cache_size = 0
slow_query_log = 1
long_query_time = 2
```

---

## 八、验证测试

### 8.1 服务状态检查

```bash
# 检查 Docker 服务
docker-compose ps

# 检查端口监听
netstat -tlnp | grep -E '80|443|5000|3306'

# 检查 Nginx 状态（传统部署）
sudo systemctl status nginx
```

### 8.2 功能测试

```bash
# 测试前端是否可访问
curl -I http://your-domain.com

# 测试 API 是否正常
curl http://your-domain.com/api/v1/auth/me

# 测试登录
curl -X POST http://your-domain.com/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"your-admin-password"}'
```

### 8.3 浏览器测试

1. 访问 `http://your-domain.com`
2. 测试登录功能（admin/admin）
3. 测试创建任务功能
4. 测试数据统计功能

---

## 九、常见问题解决方案

### 问题 1：文件权限问题

```bash
# 错误：Permission denied
# 解决方案：设置正确权限
sudo chown -R taskmanager:taskmanager ~/taskmanager
chmod -R 755 ~/taskmanager
```

### 问题 2：端口占用

```bash
# 错误：Address already in use
# 查看占用端口的进程
netstat -tlnp | grep :80

# 杀死进程
sudo kill -9 <PID>
```

### 问题 3：MySQL 连接失败

```bash
# 错误：Can't connect to MySQL server
# 解决方案：
# 1. 检查 MySQL 服务状态
sudo systemctl status mysqld

# 2. 检查防火墙设置
sudo firewall-cmd --list-all

# 3. 检查 MySQL 绑定地址
grep bind-address /etc/my.cnf
```

### 问题 4：前端资源加载失败

```bash
# 错误：404 Not Found
# 解决方案：检查 Nginx 配置和文件路径
sudo nginx -t
sudo systemctl reload nginx
```

### 问题 5：中文乱码

```bash
# 解决方案：确保数据库使用 utf8mb4
ALTER DATABASE taskmanager CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

---

## 十、部署后维护建议

### 10.1 日志管理

```bash
# 查看后端日志
docker-compose logs -f backend

# 查看 Nginx 日志
tail -f /var/log/nginx/access.log
tail -f /var/log/nginx/error.log
```

### 10.2 定期备份

```bash
# 数据库备份
mysqldump -u taskmanager -p taskmanager > taskmanager_backup.sql

# 文件备份
tar -czf taskmanager_backup_$(date +%Y%m%d).tar.gz ~/taskmanager
```

### 10.3 监控告警

| 工具 | 用途 |
|------|------|
| Prometheus + Grafana | 性能监控 |
| ELK Stack | 日志分析 |
| UptimeRobot | 服务可用性监控 |

### 10.4 版本更新

```bash
# 停止服务
docker-compose down

# 拉取最新代码
git pull

# 重新构建
docker-compose --env-file .env up -d --build

# 验证更新
docker-compose ps
```

---

## 十一、附录

### SSH 密钥登录配置

```bash
# 在本地 Windows 生成密钥
# PowerShell
ssh-keygen -t ed25519 -C "your-email@example.com"

# 将公钥上传到服务器
scp ~/.ssh/id_ed25519.pub taskmanager@your-server-ip:~/.ssh/authorized_keys

# 在服务器上设置权限
chmod 700 ~/.ssh
chmod 600 ~/.ssh/authorized_keys

# 禁用密码登录
sudo nano /etc/ssh/sshd_config
# 设置 PasswordAuthentication no
sudo systemctl restart sshd
```

### 常用命令速查

| 命令 | 用途 |
|------|------|
| `docker-compose up -d` | 启动服务 |
| `docker-compose down` | 停止服务 |
| `docker-compose logs -f` | 查看日志 |
| `docker-compose restart <service>` | 重启服务 |
| `docker-compose exec <service> <command>` | 进入容器执行命令 |
| `systemctl status <service>` | 查看服务状态 |
| `journalctl -u <service>` | 查看系统日志 |
