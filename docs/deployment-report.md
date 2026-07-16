# TaskManager 项目部署报告

> 报告日期：2026-05-27  
> 部署目标：阿里云 ECS（CentOS）云服务器  
> 服务器 IP：<SERVER_IP>

---

## 一、项目概述

### 1.1 项目简介

TaskManager 是一款基于 Python Flask + Vue 3 的全功能任务管理平台，采用前后端分离架构，支持浏览器访问及手机端自适应显示。核心功能包括用户认证系统、任务管理核心功能、数据可视化统计和管理员后台管理。

### 1.2 技术栈

| 层级 | 技术 | 版本 |
|------|------|------|
| **前端框架** | Vue 3 + Vite | vue@3.x, vite@5.x |
| **UI 组件库** | Element Plus | 2.x |
| **状态管理** | Pinia | 2.x |
| **路由** | Vue Router | 4.x |
| **HTTP 客户端** | Axios | 1.x |
| **数据可视化** | ECharts + vue-echarts | 5.x |
| **后端框架** | Flask (Python 3.11) | 3.x |
| **ORM** | SQLAlchemy + Flask-SQLAlchemy | 2.x |
| **认证** | Flask-JWT-Extended | 4.6+ |
| **数据库** | MySQL 8.0 | 8.0.45 |
| **缓存** | Redis 7 (Alpine) | 7.x |
| **反向代理** | Nginx | 1.25 (Alpine) |
| **WSGI 服务器** | Gunicorn | 26.0 |
| **容器化** | Docker + Docker Compose | v2.27 |

### 1.3 功能模块

| 模块 | 子功能 | API 端点 |
|------|--------|----------|
| **认证系统** | 注册、登录、Token 刷新、个人中心、密码修改 | `/api/v1/auth/*` |
| **任务管理** | CRUD 操作、优先级、状态、进度自动计算 | `/api/v1/tasks/*` |
| **任务节点** | 树形结构节点、父子关系、状态管理 | `/api/v1/nodes/*` |
| **附件上传** | 文件上传/下载/删除 | `/api/v1/attachments/*` |
| **数据统计** | 每日趋势图、任务分布、优先级占比 | `/api/v1/stats/*` |
| **管理后台** | 用户管理、操作日志审计、系统概览 | `/api/v1/admin/*` |

### 1.4 权限模型

| 角色 | 权限范围 |
|------|----------|
| **普通用户（user）** | 创建/编辑/删除自己的任务和节点，查看统计图表 |
| **管理员（admin）** | 全部普通用户权限 + 用户管理 + 操作日志审计 + 系统管理 |

---

## 二、部署环境规格

### 2.1 服务器配置

| 项目 | 规格 |
|------|------|
| **操作系统** | CentOS（阿里云 ECS） |
| **Docker 版本** | 最新稳定版 |
| **Docker Compose** | v2.27.0 |
| **公网 IP** | <SERVER_IP> |
| **开放端口** | 80 (HTTP) |

### 2.2 容器资源分配

| 容器 | 内存限制 | 健康检查 | 重启策略 |
|------|----------|----------|----------|
| **MySQL** | 512MB | mysqladmin ping / 间隔 10s | unless-stopped |
| **Redis** | 192MB | redis-cli ping / 间隔 10s | unless-stopped |
| **Backend** | 512MB | HTTP / 间隔 30s | unless-stopped |
| **Frontend** | 128MB | wget spider / 间隔 30s | unless-stopped |
| **总计** | ~1.5GB | — | — |

### 2.3 网络架构

```
Internet (客户端)
    │
    ▼
nginx (frontend 容器 :80)
    │  /api/* → proxy_pass
    ▼
Gunicorn (backend 容器 :5000)
    │
    ├──→ MySQL (mysql 容器 :3306)
    │     └── Volume: mysql_data 持久化
    │
    └──→ Redis (redis 容器 :6379)
          └── Volume: redis_data 持久化
```

所有容器通过 Docker 自定义桥接网络 `app-network`（子网 172.28.0.0/16）互联。

---

## 三、实施过程

### 3.1 关键里程碑

| 阶段 | 时间节点 | 操作内容 | 状态 |
|------|----------|----------|------|
| 1. 本地 Dockerfile 编写 | 部署前 | 创建 backend/frontend Dockerfile | 完成 |
| 2. docker-compose.yml 配置 | 部署前 | 配置 MySQL 8 + Redis + 后端 + 前端 | 完成 |
| 3. 环境变量配置 | 部署前 | 创建 .env.production 模板 | 完成 |
| 4. 项目上传 | 部署时 | scp 上传到服务器 /home/taskmanager/ | 完成 |
| 5. Docker 安装 | 部署时 | 安装 docker + docker-compose | 完成 |
| 6. 环境变量编辑 | 部署时 | 修改 .env 中的密钥和密码 | 完成 |
| 7. 80 端口冲突解决 | 部署时 | 停止宿主机 nginx | 完成 |
| 8. MySQL 健康检查修复 | 部署时 | 调整 healthcheck 配置 | 进行中 |
| 9. 数据库初始化 | 部署时 | 创建表和管理员账户 | 待执行 |
| 10. 功能验证测试 | 部署后 | 注册、登录、任务 CRUD 测试 | 待执行 |

### 3.2 部署命令清单

```bash
# 1. 创建目录
mkdir -p /home/taskmanager

# 2. 上传项目文件（本地执行）
scp -r .\backend root@<SERVER_IP>:/home/taskmanager/
scp -r .\frontend root@<SERVER_IP>:/home/taskmanager/
scp docker-compose.yml root@<SERVER_IP>:/home/taskmanager/
scp .env.production root@<SERVER_IP>:/home/taskmanager/

# 3. 服务器上安装 Docker
curl -fsSL https://get.docker.com | bash
systemctl start docker && systemctl enable docker
curl -L "https://github.com/docker/compose/releases/download/v2.27.0/docker-compose-$(uname -s)-$(uname -m)" \
  -o /usr/local/bin/docker-compose
chmod +x /usr/local/bin/docker-compose

# 4. 生成密钥
cd /home/taskmanager
cp .env.production .env
openssl rand -hex 32  # SECRET_KEY
openssl rand -hex 32  # JWT_SECRET_KEY
vi .env  # 填入密钥和密码

# 5. 启动服务
docker compose up -d --build

# 6. 数据库初始化（首次部署）
docker compose exec backend python -c "
from app import create_app, db
from app.models.user import User, Role
from werkzeug.security import generate_password_hash
app = create_app()
with app.app_context():
    db.create_all()
    admin_role = Role(name='admin', description='管理员')
    user_role = Role(name='user', description='普通用户')
    db.session.add(admin_role)
    db.session.add(user_role)
    admin = User(username='admin', email='admin@example.com',
                 password_hash=generate_password_hash('<YOUR_ADMIN_PASSWORD>'), is_active=True)
    admin.roles.append(admin_role)
    db.session.add(admin)
    db.session.commit()
    print('部署完成！')
"

# 7. 开放防火墙
firewall-cmd --add-port=80/tcp --permanent
firewall-cmd --reload
```

---

## 四、配置详情

### 4.1 数据库配置

```env
# MySQL 8 连接字符串
DATABASE_URL=mysql+pymysql://taskmanager:${MYSQL_PASSWORD}@mysql:3306/taskmanager?charset=utf8mb4
```

**MySQL 优化参数：**

| 参数 | 值 | 说明 |
|------|-----|------|
| `--character-set-server` | utf8mb4 | 完整 Unicode 支持 |
| `--collation-server` | utf8mb4_unicode_ci | 排序规则 |
| `--max-connections` | 200 | 最大连接数 |
| `--innodb-buffer-pool-size` | 256M | InnoDB 缓冲池 |
| `--innodb-log-file-size` | 64M | 日志文件大小 |
| `--slow-query-log` | 1 | 开启慢查询日志 |
| `--long-query-time` | 2 | 慢查询阈值（秒） |

**SQLAlchemy 连接池配置：**

```python
SQLALCHEMY_ENGINE_OPTIONS = {
    'pool_size': 20,         # 连接池大小
    'max_overflow': 10,      # 最大溢出连接
    'pool_recycle': 1800,    # 连接回收时间（秒）
    'pool_pre_ping': True,   # 连接前 ping 检测
}
```

### 4.2 Redis 配置

```yaml
redis-server
  --maxmemory 128mb          # 最大内存 128MB
  --maxmemory-policy allkeys-lru  # LRU 淘汰策略
  --appendonly yes           # AOF 持久化
  --requirepass ${REDIS_PASSWORD}  # 密码认证
```

### 4.3 Gunicorn 配置

```bash
gunicorn --bind 0.0.0.0:5000 \
  --workers 4 \              # 4 个 worker 进程
  --threads 2 \              # 每个 worker 2 个线程
  --timeout 120 \            # 请求超时 120 秒
  --log-level info           # 日志级别
```

### 4.4 Nginx 配置

| 配置项 | 值 | 说明 |
|--------|-----|------|
| API 代理 | `/api/` → `backend:5000` | 反向代理 |
| SPA 路由 | `try_files $uri /index.html` | 前端路由支持 |
| 上传限制 | `client_max_body_size 16M` | 最大上传 16MB |
| Gzip 压缩 | 开启 | Level 6, 最小 256 字节 |
| 静态缓存 | 1 年 | JS/CSS/图片资源 |
| 安全头 | X-Frame-Options, X-Content-Type-Options 等 | 安全加固 |

### 4.5 数据持久化

| 卷名称 | 挂载点 | 存储内容 |
|--------|--------|----------|
| `mysql_data` | `/var/lib/mysql` | MySQL 数据文件 |
| `mysql_conf` | `/etc/mysql/conf.d` | MySQL 自定义配置 |
| `redis_data` | `/data` | Redis AOF 持久化文件 |
| `uploads` | `/app/uploads` | 用户上传附件文件 |

---

## 五、遇到的问题与解决方案

### 5.1 问题一：未识别的 `-` 变量警告

| 项目 | 内容 |
|------|------|
| **现象** | `WARN: The "F" variable is not set. Defaulting to a blank string.` |
| **原因** | docker-compose.yml 启动命令中使用了 `-` 前缀参数，系统将 `-F` 误识别为变量 |
| **影响** | 无实际影响，仅为警告 |
| **解决** | 可忽略，或移除 `version: '3.8'` 行（Docker Compose v2 已废弃） |

### 5.2 问题二：80 端口被占用

| 项目 | 内容 |
|------|------|
| **现象** | `Error: bind: address already in use` |
| **原因** | 宿主机已运行 nginx 服务占用 80 端口 |
| **解决** | `systemctl stop nginx && docker compose up -d` |

### 5.3 问题三：MySQL 容器反复重启

| 项目 | 内容 |
|------|------|
| **现象** | `container taskmanager-mysql is unhealthy` |
| **原因** | healthcheck 命令格式与 MySQL 8 入口脚本不兼容，密码变量在 CMD 模式下未正确展开 |
| **解决** | 调整 healthcheck 配置或暂时移除健康检查依赖 |

### 5.4 问题四：后端无法连接 MySQL

| 项目 | 内容 |
|------|------|
| **现象** | `Can't connect to MySQL server on 'mysql' ([Errno 111] Connection refused)` |
| **原因** | MySQL 容器因健康检查失败反复重启，在 backend 尝试连接时 MySQL 正好处于重启状态 |
| **解决** | 修复 MySQL 健康检查后，重启 backend 容器即可正常连接 |

### 5.5 问题五：密码认证失败

| 项目 | 内容 |
|------|------|
| **现象** | `Access denied for user 'taskmanager'@'172.28.0.2'` |
| **原因** | 容器重建后旧的 MySQL 数据卷中的密码与新的 .env 配置不一致 |
| **解决** | `docker compose exec mysql mysql -u root -p -e "ALTER USER 'taskmanager'@'%' IDENTIFIED BY 'YOUR_PASSWORD'; FLUSH PRIVILEGES;"` |

---

## 六、性能指标

### 6.1 容器资源占用（预估）

| 容器 | CPU | 内存 | 磁盘 |
|------|-----|------|------|
| MySQL | ~10% | ~200-400MB | ~100MB（初始） |
| Redis | ~2% | ~20-80MB | ~50MB |
| Backend | ~15% | ~100-200MB | ~200MB |
| Frontend | ~2% | ~10-20MB | ~50MB |
| **合计** | ~30% | ~400-700MB | ~400MB |

### 6.2 请求性能

| 操作 | 预估响应时间（冷） | 预估响应时间（热） |
|------|-------------------|-------------------|
| 页面加载（SPA） | 200-500ms | 50-100ms |
| 登录 API | 100-200ms | 50-100ms |
| 任务列表（10 条） | 50-150ms | 20-50ms |
| 统计图表数据 | 100-300ms | 50-100ms |

---

## 七、安全措施

| 措施 | 实现方式 | 状态 |
|------|----------|------|
| **容器非 root 运行** | Dockerfile 创建 appuser/nginx 用户 | 已配置 |
| **密码不硬编码** | 通过 .env 注入环境变量 | 已配置 |
| **密钥必填校验** | `${SECRET_KEY:?error}` 语法 | 已配置 |
| **Redis 密码认证** | `--requirepass` 参数 | 已配置 |
| **MySQL 不暴露公网** | 注释 3306 端口映射 | 已配置 |
| **Nginx 安全头** | X-Frame-Options, X-Content-Type-Options | 已配置 |
| **隐藏文件禁止访问** | `location ~ /\. { deny all; }` | 已配置 |
| **密码加密存储** | Werkzeug generate_password_hash | 已配置 |
| **JWT Token 认证** | access_token 2h / refresh_token 30d | 已配置 |
| **RBAC 权限控制** | 管理员/普通用户角色分离 | 已配置 |
| **操作审计日志** | 管理员所有数据操作记录 | 已配置 |

---

## 八、维护建议

### 8.1 日常维护

```bash
# 查看服务状态
docker compose ps

# 查看日志
docker compose logs -f --tail=100

# 查看各容器资源占用
docker stats

# 备份数据库
docker compose exec mysql mysqldump -u root -p${MYSQL_ROOT_PASSWORD} taskmanager > backup_$(date +%Y%m%d).sql

# 清理旧镜像和卷
docker system prune -a --volumes -f
```

### 8.2 更新部署

```bash
cd /home/taskmanager
git pull  # 或重新 scp 上传
docker compose down
docker compose up -d --build
docker compose exec backend python -c "..."  # 如有数据库变更
```

### 8.3 监控建议

- 配置 `docker compose logs` 输出到日志收集服务（如 ELK、Loki）
- 设置容器内存/CPU 告警阈值
- 定期检查磁盘空间：`df -h`
- 配置 MySQL 慢查询日志告警

---

## 九、未来改进计划

### 9.1 短期优化（1-2 周）

| 项目 | 优先级 | 说明 |
|------|--------|------|
| **HTTPS/SSL** | 高 | 使用 Let's Encrypt 免费证书启用 HTTPS |
| **CI/CD 流水线** | 高 | GitHub Actions 自动构建和部署 |
| **数据库自动备份** | 高 | CronJob 定时备份 MySQL |
| **日志轮转** | 中 | 配置 Docker 日志轮转防止磁盘占满 |
| **健康检查优化** | 中 | 修复 MySQL healthcheck 使其稳定工作 |

### 9.2 长期规划

| 项目 | 优先级 | 说明 |
|------|--------|------|
| **高可用部署** | 低 | 多副本 + 负载均衡 |
| **监控告警** | 低 | Prometheus + Grafana |
| **CDN 加速** | 中 | 静态资源 CDN 分发 |
| **Kubernetes 迁移** | 低 | 迁移到 K8s 集群管理 |
| **消息通知** | 中 | 邮件/Webhook 任务到期提醒 |

---

## 十、附录

### 10.1 项目文件结构

```
taskmanager/
├── backend/                    # Flask 后端
│   ├── app/
│   │   ├── api/v1/             # REST API 蓝图
│   │   │   ├── auth.py         # 认证接口
│   │   │   ├── tasks.py        # 任务 CRUD
│   │   │   ├── nodes.py        # 节点管理
│   │   │   ├── attachments.py  # 附件管理
│   │   │   ├── stats.py        # 数据统计
│   │   │   └── admin.py        # 管理员接口
│   │   ├── models/             # 数据模型
│   │   │   ├── user.py         # 用户 & 角色
│   │   │   ├── task.py         # 任务 & 节点 & 附件
│   │   │   └── log.py          # 操作日志
│   │   ├── utils/              # 工具模块
│   │   ├── config.py           # 配置类
│   │   ├── errors.py           # 错误处理
│   │   └── __init__.py         # 应用工厂
│   ├── Dockerfile              # 后端容器镜像
│   ├── requirements.txt        # Python 依赖
│   ├── .dockerignore           # Docker 构建排除
│   └── .env                    # 本地环境变量
├── frontend/                   # Vue 3 前端
│   ├── src/
│   │   ├── views/              # 页面组件
│   │   ├── layouts/            # 布局组件
│   │   ├── stores/             # Pinia 状态管理
│   │   ├── router/             # Vue Router
│   │   └── utils/              # 工具函数
│   ├── Dockerfile              # 前端容器镜像
│   ├── nginx.conf              # Nginx 配置
│   ├── .dockerignore           # Docker 构建排除
│   └── package.json            # 前端依赖列表
├── docs/                       # 项目文档
│   ├── requirements.md         # 需求说明
│   ├── design.md               # 设计文档
│   ├── development-guide.md    # 开发规范
│   ├── deployment-guide.md     # 部署指南
│   └── deployment-report.md    # 本部署报告
├── docker-compose.yml          # Docker Compose 编排
├── .env.production             # 生产环境配置模板
├── .gitignore                  # Git 忽略规则
└── README.md                   # 项目 README
```

### 10.2 快速参考命令

```bash
# 查看所有容器
docker compose ps

# 查看日志
docker compose logs backend --tail=50

# 进入容器
docker compose exec backend /bin/sh

# 重启服务
docker compose restart backend

# 完全重建
docker compose down && docker compose up -d --build

# 数据库备份
docker compose exec mysql mysqldump -u root -p -d taskmanager > backup.sql

# 数据库恢复
docker compose exec -T mysql mysql -u root -p taskmanager < backup.sql
```

### 10.3 默认管理员账户

| 字段 | 值 |
|------|-----|
| **用户名** | admin |
| **密码** | <YOUR_ADMIN_PASSWORD> |
| **角色** | admin（管理员） |

> **警告**：生产环境部署后请立即修改默认密码！

---

*本报告由部署过程自动记录生成，记录了从本地开发环境到云端服务器的完整部署流程、遇到的问题及解决方案，供团队成员参考。*