# TaskManager - 全功能任务管理平台

基于 Python Flask + Vue 3 的前后端分离任务管理平台，支持多端自适应访问。

## 项目概述

TaskManager 是一个企业级任务管理平台，提供完整的任务创建、节点管理、进度追踪、数据统计等功能。系统采用 RBAC 权限模型，区分管理员与普通用户角色，所有操作均有审计日志记录。

### 核心功能

- **用户认证**：注册、登录、密码修改、密码找回（JWT）
- **任务管理**：创建、编辑、删除、归档任务，支持优先级和日期设置
- **节点系统**：树形节点结构，支持富文本内容、工时记录、附件上传
- **进度追踪**：基于叶子节点完成度自动计算任务进度
- **数据统计**：每日完成情况折线图、趋势分析、任务概览
- **权限管理**：管理员/普通用户角色，管理员可管理用户和查看操作日志
- **操作日志**：记录所有数据操作，支持按用户、模块、时间筛选
- **响应式设计**：桌面端和移动端自适应

## 技术栈

| 层级 | 技术 |
|------|------|
| 前端框架 | Vue 3 + Composition API |
| UI 组件库 | Element Plus |
| 状态管理 | Pinia |
| 路由 | Vue Router 4 |
| HTTP 客户端 | Axios |
| 图表 | ECharts + vue-echarts |
| 构建工具 | Vite 5 |
| 后端框架 | Flask 3 |
| ORM | Flask-SQLAlchemy |
| 认证 | Flask-JWT-Extended |
| 数据库 | SQLite (开发) / MySQL 8.0 (生产) |
| 缓存 | SimpleCache (开发) / Redis 7 (生产) |
| 监控 | Prometheus + Grafana + Alertmanager |
| 部署 | Docker Compose + Nginx + Gunicorn |

## 项目结构

```
taskmanager/
├── backend/                    # 后端服务
│   ├── app/
│   │   ├── __init__.py         # 应用工厂，扩展初始化
│   │   ├── config.py           # 配置类（开发/测试/生产）
│   │   ├── errors.py           # 全局错误处理
│   │   ├── api/
│   │   │   └── v1/             # API v1 版本
│   │   │       ├── __init__.py # 蓝图注册
│   │   │       ├── auth.py     # 认证接口（注册/登录/密码）
│   │   │       ├── tasks.py    # 任务 CRUD + 操作日志
│   │   │       ├── nodes.py    # 节点 CRUD + 操作日志
│   │   │       ├── attachments.py  # 附件上传/删除
│   │   │       ├── stats.py    # 数据统计接口
│   │   │       └── admin.py    # 管理员接口（用户/日志/角色）
│   │   ├── models/
│   │   │   ├── __init__.py     # 模型导出
│   │   │   ├── user.py         # 用户 & 角色模型
│   │   │   ├── task.py         # 任务、节点、附件模型
│   │   │   └── log.py          # 操作日志模型
│   │   └── utils/
│   │       ├── auth.py         # 权限装饰器（admin_required）
│   │       └── logger.py       # 操作日志装饰器（log_operation）
│   ├── migrations/             # 数据库迁移脚本
│   ├── instance/               # SQLite 数据库文件（开发）
│   ├── .env                    # 环境变量（不入库）
│   ├── requirements.txt        # Python 依赖
│   ├── run.py                  # 启动入口 + CLI 命令
│   └── Dockerfile              # 后端容器构建
├── frontend/                   # 前端应用
│   ├── src/
│   │   ├── main.js             # 应用入口
│   │   ├── App.vue             # 根组件
│   │   ├── router/
│   │   │   └── index.js        # 路由配置 + 权限守卫
│   │   ├── stores/
│   │   │   ├── auth.js         # 认证状态（token/user/isAdmin）
│   │   │   └── tasks.js        # 任务状态
│   │   ├── utils/
│   │   │   └── api.js          # Axios 封装 + 拦截器
│   │   ├── layouts/
│   │   │   └── MainLayout.vue  # 主布局（侧边栏 + 管理员菜单）
│   │   ├── views/
│   │   │   ├── admin/          # 管理员页面
│   │   │   │   ├── Admin.vue   # 管理主页（统计 + 快捷操作）
│   │   │   │   ├── Users.vue   # 用户管理
│   │   │   │   └── Logs.vue    # 操作日志
│   │   │   ├── auth/           # 认证页面
│   │   │   │   ├── Login.vue
│   │   │   │   └── Register.vue
│   │   │   ├── tasks/          # 任务页面
│   │   │   │   ├── TaskList.vue
│   │   │   │   ├── TaskCreate.vue
│   │   │   │   ├── TaskDetail.vue
│   │   │   │   └── TaskEdit.vue
│   │   │   ├── Dashboard.vue   # 仪表盘
│   │   │   ├── Stats.vue       # 数据统计
│   │   │   └── Profile.vue     # 个人设置
│   │   ├── components/
│   │   │   └── NodeItem.vue    # 节点组件
│   │   └── styles/
│   │       └── global.scss     # 全局样式 + 响应式断点
│   ├── index.html
│   ├── vite.config.js          # Vite 配置 + 代理
│   ├── nginx.conf              # Nginx 生产配置
│   ├── package.json
│   └── Dockerfile              # 前端容器构建
├── docker-compose.yml          # 容器编排
├── .gitignore
└── README.md
```

## 环境要求

| 工具 | 最低版本 |
|------|----------|
| Python | 3.11+ |
| Node.js | 18+ |
| npm | 9+ |
| Docker | 24+ (生产部署) |
| Docker Compose | 2.20+ (生产部署) |

## 快速开始

### 1. 克隆项目

```bash
git clone <repository-url>
cd taskmanager
```

### 2. 后端启动

```bash
cd backend

# 创建虚拟环境
python -m venv .venv
# Windows
.venv\Scripts\activate
# Linux/macOS
source .venv/bin/activate

# 安装依赖
pip install -r requirements.txt

# 初始化数据库
python -m flask init-db

# 创建管理员账户
python -m flask create-admin

# 启动开发服务器
python run.py
```

后端默认运行在 http://localhost:5000

### 3. 前端启动

```bash
cd frontend

# 安装依赖
npm install

# 启动开发服务器
npm run dev
```

前端默认运行在 http://localhost:3000，API 请求自动代理到后端。

### 4. Docker 部署（生产）

```bash
# 在项目根目录
docker-compose up -d
```

服务启动后访问 http://localhost 即可。

## API 概览

### 认证接口

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/api/v1/auth/register` | 用户注册 |
| POST | `/api/v1/auth/login` | 用户登录 |
| POST | `/api/v1/auth/refresh` | 刷新 Token |
| GET | `/api/v1/auth/me` | 获取当前用户 |
| POST | `/api/v1/auth/change-password` | 修改密码 |
| POST | `/api/v1/auth/forgot-password` | 密码找回 |
| POST | `/api/v1/auth/reset-password` | 重置密码 |

### 任务接口

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/v1/tasks` | 任务列表（分页/筛选/排序） |
| POST | `/api/v1/tasks` | 创建任务 |
| GET | `/api/v1/tasks/:id` | 任务详情（含节点树） |
| PUT | `/api/v1/tasks/:id` | 更新任务 |
| DELETE | `/api/v1/tasks/:id` | 删除任务 |
| POST | `/api/v1/tasks/:id/archive` | 归档任务 |

### 节点接口

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/v1/tasks/:id/nodes` | 获取节点树 |
| POST | `/api/v1/tasks/:id/nodes` | 创建节点 |
| PUT | `/api/v1/tasks/:id/nodes/:nid` | 更新节点 |
| DELETE | `/api/v1/tasks/:id/nodes/:nid` | 删除节点 |

### 统计接口

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/v1/stats/overview` | 任务概览统计 |
| GET | `/api/v1/stats/daily` | 每日完成统计 |
| GET | `/api/v1/stats/trend` | 趋势分析 |

### 管理员接口

| 方法 | 路径 | 说明 | 权限 |
|------|------|------|------|
| GET | `/api/v1/admin/users` | 用户列表 | admin |
| POST | `/api/v1/admin/users` | 创建用户 | admin |
| GET | `/api/v1/admin/users/:id` | 用户详情 | admin |
| PUT | `/api/v1/admin/users/:id` | 更新用户 | admin |
| DELETE | `/api/v1/admin/users/:id` | 删除用户 | admin |
| GET | `/api/v1/admin/logs` | 操作日志 | admin |
| GET | `/api/v1/admin/logs/stats` | 日志统计 | admin |
| GET | `/api/v1/admin/roles` | 角色列表 | admin |
| POST | `/api/v1/admin/roles` | 创建角色 | admin |
| DELETE | `/api/v1/admin/roles/:id` | 删除角色 | admin |

## 权限模型

| 角色 | 权限范围 |
|------|----------|
| `admin` | 全部权限：用户管理、日志查看、角色管理、所有任务操作 |
| `user` | 任务管理：创建/编辑/删除自己的任务和节点 |

- 管理员侧边栏显示「系统管理」菜单
- 普通用户无法访问 `/admin` 路由和 API
- 所有数据写操作自动记录审计日志

## 环境变量

### 后端 (.env)

| 变量 | 说明 | 默认值 |
|------|------|--------|
| `FLASK_ENV` | 运行环境 | `development` |
| `SECRET_KEY` | 应用密钥 | - |
| `JWT_SECRET_KEY` | JWT 密钥 | - |
| `DATABASE_URL` | 数据库连接 | `sqlite:///taskmanager_dev.db` |
| `UPLOAD_FOLDER` | 上传目录 | `uploads` |
| `CACHE_TYPE` | 缓存类型 | `SimpleCache` |
| `CACHE_REDIS_URL` | Redis 连接 | - |

## 贡献指南

1. Fork 本仓库
2. 创建功能分支：`git checkout -b feature/your-feature`
3. 提交更改：`git commit -m 'Add some feature'`
4. 推送分支：`git push origin feature/your-feature`
5. 提交 Pull Request

### 代码规范

- **Python**：遵循 PEP 8，使用 4 空格缩进
- **JavaScript/Vue**：使用 2 空格缩进，组件使用 `<script setup>` 语法
- **提交信息**：使用中文，格式为 `类型: 描述`（如 `feat: 添加用户导出功能`）
- **API 响应**：统一使用 `{ success, message, data }` 格式

### 分支命名

- `feature/` - 新功能
- `fix/` - Bug 修复
- `refactor/` - 代码重构
- `docs/` - 文档更新

## License

MIT
