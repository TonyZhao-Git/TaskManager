# TaskManager 项目技术详解文档

> 版本：v1.0  
> 更新日期：2026-05-27  
> 本文档详细解析项目中每个工作流程、业务逻辑和功能模块

---

## 目录

- [一、项目架构总览](#一项目架构总览)
- [二、数据模型与关系](#二数据模型与关系)
- [三、工作流程详解](#三工作流程详解)
- [四、业务逻辑解析](#四业务逻辑解析)
- [五、功能模块详解](#五功能模块详解)
- [六、前后端交互机制](#六前后端交互机制)
- [七、安全与权限体系](#七安全与权限体系)
- [八、缓存与性能优化](#八缓存与性能优化)
- [九、关键算法与设计模式](#九关键算法与设计模式)
- [十、模块关联关系图](#十模块关联关系图)

---

## 一、项目架构总览

### 1.1 整体架构

```
┌─────────────────────────────────────────────────────────┐
│                     用户浏览器                            │
│              (PC Chrome / 手机 Safari)                    │
└────────────────────────┬────────────────────────────────┘
                         │ HTTP/HTTPS
                         ▼
┌─────────────────────────────────────────────────────────┐
│              Nginx (taskmanager-frontend)                │
│  ┌──────────────────┐  ┌──────────────────────────────┐ │
│  │  静态资源服务      │  │  API 反向代理                 │ │
│  │  / → index.html  │  │  /api/* → backend:5000       │ │
│  │  SPA 路由处理     │  │  proxy_set_header            │ │
│  └──────────────────┘  └──────────────────────────────┘ │
└────────────────────────┬────────────────────────────────┘
                         │
          ┌──────────────┼──────────────┐
          ▼              ▼              ▼
┌──────────────┐ ┌──────────────┐ ┌──────────────┐
│   Vue 3 SPA  │ │  Flask API   │ │   Gunicorn   │
│   前端应用    │ │  后端路由     │ │  WSGI 服务器  │
│   :80        │ │  /api/v1/*   │ │  4workers     │
│              │ │  :5000       │ │  2threads     │
└──────────────┘ └──────┬───────┘ └──────────────┘
                        │
            ┌───────────┼───────────┐
            ▼                       ▼
   ┌──────────────┐        ┌──────────────┐
   │   MySQL 8    │        │  Redis 7     │
   │   数据持久化  │        │  缓存/会话    │
   │   :3306      │        │  :6379       │
   └──────────────┘        └──────────────┘
```

### 1.2 技术栈清单

| 层级 | 技术 | 版本 | 用途 |
|------|------|------|------|
| 前端框架 | Vue 3 | ^3.4 | 响应式 UI 构建 |
| 状态管理 | Pinia | ^2.1 | 全局状态（auth/tasks） |
| 路由 | Vue Router | ^4.3 | SPA 路由与权限守卫 |
| UI 组件库 | Element Plus | ^2.5 | 交互组件 |
| 图表 | ECharts + vue-echarts | ^5.5 | 数据可视化 |
| 富文本 | Quill | ^2.0 | 节点内容编辑 |
| HTTP 客户端 | Axios | ^1.6 | API 请求与拦截 |
| 日期处理 | Day.js | ^1.11 | 日期格式化 |
| 后端框架 | Flask | ^3.0 | RESTful API |
| ORM | Flask-SQLAlchemy | ^3.1 | 数据库操作 |
| 认证 | Flask-JWT-Extended | ^4.6 | JWT Token 管理 |
| 缓存 | Flask-Caching | ^2.1 | Redis 缓存封装 |
| 数据库迁移 | Flask-Migrate | ^4.0 | 数据库版本管理 |
| 跨域 | Flask-CORS | ^4.0 | CORS 支持 |
| WSGI 服务器 | Gunicorn | ^21.2 | 生产环境部署 |
| 数据库 | MySQL | 8.0 | 关系型数据存储 |
| 缓存 | Redis | 7-alpine | 缓存与持久化 |
| 反向代理 | Nginx | 1.25-alpine | 静态资源与代理 |
| 容器化 | Docker + Compose | 24+/v2 | 服务编排 |

### 1.3 请求生命周期

一个完整的 API 请求从发起到响应的全过程：

```
用户操作（点击/输入）
  │
  ▼
Vue 组件调用 Pinia Store 方法
  │
  ▼
Store 调用 api.js（Axios 实例）
  │
  ▼
请求拦截器：注入 Authorization: Bearer <token>
  │
  ▼
Nginx 接收请求
  ├── /api/* → proxy_pass → Gunicorn → Flask
  └── 其他 → 返回静态资源 / index.html（SPA fallback）
  │
  ▼
Flask 路由匹配
  │
  ▼
@jwt_required() 验证 Token
  │
  ▼
@admin_required 检查权限（如需要）
  │
  ▼
@log_operation 记录操作日志（写操作）
  │
  ▼
业务逻辑处理（查询/修改数据库）
  │
  ▼
@cache.cached 缓存处理（读操作）
  │
  ▼
返回 JSON 响应
  │
  ▼
响应拦截器：
  ├── 200 → 返回数据
  ├── 401 → 尝试刷新 Token → 重试请求
  └── 401（刷新失败）→ 清除登录状态 → 跳转 /login
```

---

## 二、数据模型与关系

### 2.1 实体关系图（ER Diagram）

```
┌──────────────┐     ┌──────────────┐     ┌──────────────┐
│    users     │     │  user_roles  │     │    roles     │
├──────────────┤     ├──────────────┤     ├──────────────┤
│ id (PK)      │────▶│ user_id (FK) │────▶│ id (PK)      │
│ username     │     │ role_id (FK) │     │ name         │
│ email        │     └──────────────┘     │ description  │
│ password_hash│          多对多           └──────────────┘
│ is_active    │
│ last_login   │
└──────┬───────┘
       │ 1:N
       ▼
┌──────────────┐     ┌──────────────┐     ┌──────────────┐
│    tasks     │     │  task_nodes  │     │ attachments  │
├──────────────┤     ├──────────────┤     ├──────────────┤
│ id (PK)      │────▶│ id (PK)      │────▶│ id (PK)      │
│ name         │     │ task_id (FK) │     │ filename     │
│ description  │     │ parent_id(FK)│←──┐ │ file_path    │
│ status       │     │ name         │   │ │ file_size    │
│ priority     │     │ description  │   │ │ node_id (FK) │
│ progress     │     │ content      │   │ └──────────────┘
│ start_date   │     │ completed    │   │
│ end_date     │     │ completed_at │   │  自引用
│ user_id (FK) │     │ planned_date │───┘  (parent_id → id)
└──────────────┘     │ work_hours   │
                     │ order        │
                     └──────────────┘

┌──────────────┐
│operation_logs│
├──────────────┤
│ id (PK)      │
│ user_id (FK) │
│ username     │
│ action       │
│ module       │
│ target_id    │
│ target_name  │
│ ip_address   │
│ user_agent   │
│ request_data │
│ response_data│
│ success      │
│ error_message│
│ created_at   │
└──────────────┘
```

### 2.2 模型字段详解

#### User（用户）

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | Integer | PK, 自增 | 用户唯一标识 |
| username | String(50) | UNIQUE, NOT NULL, INDEX | 登录用户名 |
| email | String(120) | UNIQUE, NOT NULL, INDEX | 邮箱地址 |
| password_hash | String(256) | NOT NULL | bcrypt 加密后的密码 |
| is_active | Boolean | 默认 True | 账号启用/禁用 |
| email_verified | Boolean | 默认 False | 邮箱验证状态 |
| last_login | DateTime | 可空 | 最后登录时间 |
| roles | Relationship | 多对多 | 通过 user_roles 关联 |

**关键方法：**

- `set_password(password)` — 使用 `werkzeug.security.generate_password_hash` 加密
- `check_password(password)` — 使用 `check_password_hash` 验证
- `has_role(role_name)` — 遍历 roles 列表检查角色
- `is_admin` (property) — 等价于 `has_role('admin')`
- `to_dict()` — 序列化为 JSON，roles 输出为名称列表 `['admin']`

#### Task（任务）

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | Integer | PK | 任务唯一标识 |
| name | String(200) | NOT NULL | 任务名称 |
| description | Text | 默认空 | 任务描述 |
| status | String(20) | 默认 'pending' | pending/in_progress/completed/archived |
| priority | String(20) | 默认 'medium' | low/medium/high/urgent |
| progress | Float | 默认 0.0 | 自动计算的进度百分比 |
| start_date | DateTime | 可空 | 计划开始日期 |
| end_date | DateTime | 可空 | 计划截止日期 |
| user_id | Integer | FK → users.id, INDEX | 所属用户 |

**关键方法：**

- `update_progress()` — **核心算法**，基于叶子节点完成度自动计算进度（详见第九章）
- `to_dict(include_nodes=False)` — 序列化，include_nodes=True 时递归包含节点树

#### TaskNode（任务节点）

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | Integer | PK | 节点唯一标识 |
| name | String(200) | NOT NULL | 节点名称 |
| description | Text | 默认空 | 节点描述 |
| content | Text | 默认空 | Quill 富文本内容 |
| completed | Boolean | 默认 False | 完成状态 |
| completed_at | DateTime | 可空 | 完成时间 |
| planned_date | DateTime | 可空 | 计划完成时间 |
| work_hours | Float | 默认 0 | 工时 |
| order | Integer | 默认 0 | 排序序号 |
| task_id | Integer | FK → task_nodes.id, INDEX | 所属任务 |
| parent_id | Integer | FK → task_nodes.id, INDEX | 父节点（自引用） |

**树形结构设计：**

- `parent_id = None` → 根节点
- `parent_id = 某节点id` → 该节点的子节点
- 支持无限层级嵌套

#### Attachment（附件）

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | Integer | PK | 附件唯一标识 |
| filename | String(255) | NOT NULL | 原始文件名 |
| file_path | String(500) | NOT NULL | 服务器存储路径 |
| file_size | Integer | 默认 0 | 文件大小（字节） |
| node_id | Integer | FK → task_nodes.id | 所属节点 |

**文件存储路径规则：** `uploads/{task_id}/{node_id}/{uuid}.{ext}`

#### OperationLog（操作日志）

| 字段 | 类型 | 说明 |
|------|------|------|
| id | Integer | 日志唯一标识 |
| user_id | Integer | 操作用户 ID |
| username | String(50) | 操作用户名（冗余存储） |
| action | String(50) | 操作类型：create/update/delete/query |
| module | String(50) | 操作模块：tasks/nodes/attachments/users |
| target_id | Integer | 操作目标 ID |
| target_name | String(200) | 操作目标名称 |
| ip_address | String(50) | 客户端 IP |
| user_agent | String(500) | 浏览器 UA |
| request_data | Text | 请求体 JSON |
| response_data | Text | 响应体 JSON |
| success | Boolean | 操作是否成功 |
| error_message | Text | 错误信息（失败时） |

---

## 三、工作流程详解

### 3.1 用户注册流程

```
触发条件：用户在 /register 页面提交注册表单

执行步骤：
1. 前端 Register.vue 收集 username, email, password
2. 调用 authStore.register() → api.post('/auth/register', data)
3. 后端 auth.register() 处理：
   a. 验证请求数据非空
   b. 验证用户名长度（3-50）
   c. validate_email() — 正则校验邮箱格式
   d. validate_password() — 校验密码强度：
      - 长度 ≥ 8
      - 包含大写字母
      - 包含小写字母
      - 包含数字
   e. 检查用户名唯一性（User.query.filter_by(username)）
   f. 检查邮箱唯一性（User.query.filter_by(email)）
   g. 获取 'user' 角色（不存在则自动创建）
   h. 创建 User 对象，set_password() 加密密码
   i. user.roles.append(user_role) 分配角色
   j. db.session.commit() 持久化
   k. 生成 JWT access_token + refresh_token
4. 前端接收响应：
   a. 存储 token 到 localStorage
   b. 存储 user 信息到 Pinia store
   c. router.push('/') 跳转首页

预期结果：
- 成功：201，自动登录并跳转仪表盘
- 失败：400/409，显示具体错误信息
```

**数据流转：**

```
Register.vue → authStore.register()
    → POST /api/v1/auth/register {username, email, password}
        → auth.py:register()
            → validate_email() / validate_password()
            → User.set_password() → generate_password_hash()
            → user.roles.append(Role)
            → db.session.commit()
            → create_access_token() / create_refresh_token()
    ← {success, data: {user, access_token, refresh_token}}
→ localStorage.setItem('access_token')
→ authStore.user = user
→ router.push('/')
```

### 3.2 用户登录流程

```
触发条件：用户在 /login 页面提交登录表单

执行步骤：
1. 前端 Login.vue 收集 username, password, remember
2. 调用 authStore.login() → api.post('/auth/login', data)
3. 后端 auth.login() 处理：
   a. 支持用户名或邮箱登录：
      User.query.filter((username == login_name) | (email == login_name))
   b. user.check_password(password) 验证密码
   c. 检查 user.is_active（禁用账号返回 403）
   d. 更新 user.last_login
   e. 生成 JWT Token 对
4. 前端处理同注册

预期结果：
- 成功：200，跳转仪表盘
- 失败：401 用户名或密码错误 / 403 账号已禁用
```

### 3.3 Token 刷新流程

```
触发条件：API 请求返回 401（Token 过期）

执行步骤：
1. Axios 响应拦截器捕获 401 错误
2. 检查 originalRequest._retry 防止无限循环
3. 调用 authStore.refreshAccessToken()
   → POST /api/v1/auth/refresh
   → Headers: Authorization: Bearer <refresh_token>
4. 后端 auth.refresh()：
   a. @jwt_required(refresh=True) 验证 refresh_token
   b. create_access_token() 生成新的 access_token
5. 前端更新 localStorage 中的 token
6. 用新 Token 重试原始请求

预期结果：
- 成功：用户无感知地继续操作
- 失败（refresh_token 也过期）：logout() → 跳转 /login
```

### 3.4 任务创建流程

```
触发条件：用户在 /tasks/create 页面提交任务表单

执行步骤：
1. 前端 TaskCreate.vue 收集 name, description, start_date, end_date, priority
2. 调用 taskStore.createTask() → api.post('/tasks', data)
3. 后端 tasks.create_task() 处理：
   a. @jwt_required() 验证登录状态
   b. @log_operation('create', 'tasks') 记录操作日志
   c. 验证任务名称非空
   d. 验证优先级值合法（low/medium/high/urgent）
   e. 解析并验证日期格式（ISO 8601）
   f. 验证 start_date ≤ end_date
   g. 创建 Task 对象，关联 user_id
   h. db.session.commit()
   i. cache.delete(f'user_tasks_{user_id}') 清除缓存
4. 前端跳转到任务详情页

预期结果：
- 成功：201，跳转 /tasks/{id}
- 失败：400 参数验证错误
```

### 3.5 节点创建与进度计算流程

```
触发条件：用户在任务详情页点击"添加节点"或"添加子节点"

执行步骤：
1. 前端弹出对话框，收集 name, description, parent_id, planned_date, work_hours
2. 调用 taskStore.createNode(taskId, data) → api.post('/tasks/{id}/nodes', data)
3. 后端 nodes.create_node() 处理：
   a. 验证任务存在且属于当前用户
   b. 如果指定 parent_id，验证父节点存在且属于同一任务
   c. 计算排序位置：MAX(order) + 1（同 parent_id 下）
   d. 创建 TaskNode 对象
   e. db.session.commit()
   f. ★ task.update_progress() 自动计算任务进度
   g. db.session.commit()（保存更新后的进度）
   h. 清除缓存
4. 前端刷新任务详情

update_progress() 核心算法：
   a. 获取任务所有节点
   b. 找出所有叶子节点（id 不在其他节点的 parent_id 中的节点）
   c. 如果没有叶子节点，则所有节点视为叶子
   d. progress = (已完成叶子数 / 总叶子数) × 100
   e. 自动状态转换：
      - progress == 100 → status = 'completed'
      - progress > 0 且 status == 'pending' → status = 'in_progress'

预期结果：
- 节点创建成功，任务进度自动更新
- 父节点不参与进度计算，只有叶子节点参与
```

### 3.6 节点完成切换流程

```
触发条件：用户在任务详情页勾选/取消勾选节点的 checkbox

执行步骤：
1. 前端 NodeItem.vue 监听 checkbox change 事件
2. 调用 taskStore.updateNode(taskId, nodeId, {completed: true/false})
3. 后端 nodes.update_node() 处理：
   a. 更新 node.completed
   b. 如果 completed=True，记录 completed_at 时间
   c. db.session.commit()
   d. task.update_progress() 重新计算进度
   e. db.session.commit()
4. 前端刷新任务数据

预期结果：
- 节点状态切换，任务进度实时更新
- 所有叶子节点完成时，任务自动标记为 completed
```

### 3.7 附件上传流程

```
触发条件：用户在节点编辑对话框中上传文件

执行步骤：
1. 前端 el-upload 组件选择文件
2. POST /api/v1/tasks/{task_id}/nodes/{node_id}/attachments
   Content-Type: multipart/form-data
3. 后端 attachments.upload_attachment() 处理：
   a. 验证任务和节点存在
   b. 检查文件存在性
   c. allowed_file() 验证文件类型：
      允许：txt, pdf, png, jpg, jpeg, gif, doc, docx, xls, xlsx, zip, rar
   d. secure_filename() 安全化文件名
   e. 生成 UUID 文件名防止冲突
   f. 创建目录 uploads/{task_id}/{node_id}/
   g. 保存文件到磁盘
   h. 创建 Attachment 记录
   i. db.session.commit()

预期结果：
- 文件保存到服务器磁盘
- 数据库记录文件元信息
- 节点附件列表实时更新
```

### 3.8 管理员用户管理流程

```
触发条件：管理员在 /admin/users 页面操作

查看用户列表：
1. GET /api/v1/admin/users?page=1&per_page=20&search=keyword
2. @admin_required 验证管理员权限
3. 支持按用户名/邮箱模糊搜索
4. 分页返回用户列表

创建用户：
1. POST /api/v1/admin/users {username, email, password, role}
2. 验证字段非空、唯一性
3. 分配指定角色
4. 返回 201

更新用户：
1. PUT /api/v1/admin/users/{id} {username, email, password, is_active, role}
2. 支持修改用户名、邮箱、密码、启用状态、角色
3. 角色变更时替换整个 roles 列表

删除用户：
1. DELETE /api/v1/admin/users/{id}
2. 禁止删除管理员账户
3. 级联删除用户的任务和关联数据

预期结果：
- 管理员可完整管理所有用户
- 普通用户无权访问（返回 403）
```

### 3.9 操作日志记录流程

```
触发条件：任何被 @log_operation 装饰器标记的 API 被调用

执行步骤（装饰器内部）：
1. 从 JWT 获取 user_id 和 username
2. 从 kwargs 提取 target_id（task_id/node_id/attachment_id）
3. 序列化 request body 为 JSON（POST/PUT/DELETE）
4. 执行原始函数
5. 成功时：
   a. 从响应中提取 target_name
   b. 创建 OperationLog(success=True)
   c. db.session.add(log) + commit()
6. 失败时：
   a. 创建 OperationLog(success=False, error_message=str(e))
   b. db.session.add(log) + commit()
   c. 重新抛出异常

被记录的操作：
- tasks: create, update, delete
- nodes: create, update, delete
- （attachments 和 admin 操作未装饰，可扩展）

预期结果：
- 每次数据写操作自动记录到 operation_logs 表
- 管理员可在 /admin/logs 查看和筛选日志
```

### 3.10 数据统计查询流程

```
触发条件：用户访问 /stats 页面

概览统计 (overview)：
1. GET /api/v1/stats/overview
2. 聚合查询：
   - 总任务数 / 已完成 / 进行中 / 待开始
   - 逾期任务数（end_date < now 且未完成）
   - 总工时（SUM(work_hours)）
   - 各优先级任务分布

每日统计 (daily)：
1. GET /api/v1/stats/daily?days=30
2. 按天 GROUP BY 完成的节点数 + 创建的任务数
3. 生成完整日期范围（补零）

趋势统计 (trend)：
1. GET /api/v1/stats/trend?period=week|month|quarter
2. 按天统计完成节点数 + 工时
3. 支持 7/30/90 天周期

预期结果：
- 前端使用 ECharts 渲染折线图、柱状图、饼图
- 数据仅包含当前用户的任务
```

---

## 四、业务逻辑解析

### 4.1 进度自动计算逻辑

**设计思路：** 任务的进度不应由用户手动填写，而应根据底层节点的完成情况自动推导。

**数据流转：**

```
用户勾选节点 checkbox
  → node.completed = True
  → task.update_progress() 被调用
    → 查询所有节点
    → 识别叶子节点集合
    → progress = 叶子完成数 / 叶子总数 × 100
    → 自动状态转换
  → 前端展示更新后的进度条和状态标签
```

**关键算法 — 叶子节点识别：**

```python
all_nodes = TaskNode.query.filter_by(task_id=self.id).all()

# 收集所有作为 parent_id 出现的节点 ID
parent_ids = {n.parent_id for n in all_nodes if n.parent_id}

# 叶子节点 = id 不在 parent_ids 中的节点
leaf_nodes = [n for n in all_nodes if n.id not in parent_ids]

# 边界情况：如果没有叶子节点（所有节点都是父节点），则全部视为叶子
if not leaf_nodes:
    leaf_nodes = all_nodes
```

**为什么只统计叶子节点：** 如果一个父节点有 3 个子节点，父节点的完成应由子节点决定，而非独立计算。统计叶子节点避免了重复计算。

### 4.2 树形节点构建逻辑

**设计思路：** 节点使用 `parent_id` 自引用实现无限层级嵌套，前端需要树形结构渲染。

**后端构建树（nodes.py get_nodes）：**

```python
# 1. 查询所有节点（扁平列表）
nodes = TaskNode.query.filter_by(task_id=task_id).order_by(TaskNode.order).all()

# 2. 建立 id → dict 映射
node_dict = {n.id: n.to_dict() for n in nodes}

# 3. 遍历，将子节点挂到父节点的 children 下
tree = []
for n in nodes:
    node_data = node_dict[n.id]
    node_data['children'] = []
    if n.parent_id and n.parent_id in node_dict:
        node_dict[n.parent_id].setdefault('children', []).append(node_data)
    else:
        tree.append(node_data)  # 根节点
```

**前端递归渲染（NodeItem.vue）：**

```vue
<NodeItem
  v-for="child in node.children"
  :key="child.id"
  :node="child"
  :task-id="taskId"
  @refresh="$emit('refresh')"
  @add-child="$emit('addChild', $event)"
/>
```

NodeItem 是递归组件，自身渲染节点内容，同时递归渲染 `children`。

### 4.3 JWT 认证与刷新逻辑

**设计思路：** 使用双 Token 机制，access_token 短期有效（2小时），refresh_token 长期有效（30天）。

**Token 生命周期：**

```
登录/注册成功
  → 签发 access_token (2h) + refresh_token (30d)
  → 前端存储到 localStorage

每次 API 请求
  → 请求拦截器注入 Authorization: Bearer <access_token>

access_token 过期
  → 后端返回 401
  → 响应拦截器捕获 401
  → 用 refresh_token 请求 /auth/refresh
  → 获取新 access_token
  → 重试原始请求

refresh_token 也过期
  → 刷新失败
  → 清除 localStorage
  → 跳转 /login
```

**JWT 回调处理：**

| 回调 | 触发条件 | 响应 |
|------|----------|------|
| expired_token_loader | Token 过期 | 401 "Token已过期" |
| invalid_token_loader | Token 无效/篡改 | 401 "无效的Token" |
| unauthorized_loader | 缺少 Token | 401 "缺少认证Token" |

### 4.4 权限控制逻辑

**设计思路：** 基于角色的访问控制（RBAC），通过多对多关系实现用户-角色绑定。

**权限判断链路：**

```
前端路由守卫 (router.beforeEach)
  ├── requiresAuth && !isAuthenticated → /login
  ├── requiresAdmin && !isAdmin → /
  └── guest && isAuthenticated → /

后端权限验证
  ├── @jwt_required() → 验证 Token 有效性
  └── @admin_required → 验证用户 is_admin 属性

前端界面渲染
  ├── MainLayout.vue: v-if="authStore.isAdmin" 控制菜单显示
  └── isAdmin = user.roles.includes('admin')
```

**admin_required 装饰器实现：**

```python
def admin_required(fn):
    @wraps(fn)
    @jwt_required()           # 先验证 JWT
    def wrapper(*args, **kwargs):
        user_id = int(get_jwt_identity())
        user = User.query.get(user_id)
        if not user or not user.is_admin:
            return jsonify({...}), 403
        return fn(*args, **kwargs)
    return wrapper
```

### 4.5 操作日志记录逻辑

**设计思路：** 使用 Python 装饰器模式，以非侵入方式记录所有数据写操作。

**装饰器工作原理：**

```python
@log_operation(action='create', module='tasks')
def create_task():
    # 业务逻辑
    pass
```

等价于：

```python
def create_task():
    # 1. 前置：获取用户信息、请求数据
    # 2. 执行：调用原始函数
    # 3. 后置：记录日志（成功/失败）
    pass
```

**记录的信息：**

| 信息 | 来源 |
|------|------|
| user_id, username | JWT Token → User 查询 |
| action, module | 装饰器参数 |
| target_id | URL 路径参数 (kwargs) |
| target_name | 响应 JSON 中的 data.name |
| ip_address | request.headers (X-Forwarded-For / X-Real-IP) |
| user_agent | request.headers['User-Agent'] |
| request_data | request.get_json() 序列化 |
| response_data | 响应 JSON 序列化 |
| success / error_message | try/except 捕获 |

---

## 五、功能模块详解

### 5.1 认证模块 (auth)

**源文件：** [backend/app/api/v1/auth.py](file:///f:/work_zt/trae_project/taskmanager/backend/app/api/v1/auth.py)

| API | 方法 | 路径 | 认证 | 功能 |
|-----|------|------|------|------|
| register | POST | /auth/register | 无 | 用户注册 |
| login | POST | /auth/login | 无 | 用户登录 |
| refresh | POST | /auth/refresh | refresh_token | 刷新 Token |
| get_me | GET | /auth/me | access_token | 获取当前用户 |
| change_password | POST | /auth/change-password | access_token | 修改密码 |
| forgot_password | POST | /auth/forgot-password | 无 | 密码找回（预留） |

**前端页面：**

- [Login.vue](file:///f:/work_zt/trae_project/taskmanager/frontend/src/views/auth/Login.vue) — 登录表单，支持用户名/邮箱登录
- [Register.vue](file:///f:/work_zt/trae_project/taskmanager/frontend/src/views/auth/Register.vue) — 注册表单，含密码强度校验

**交互逻辑：**

1. 登录/注册成功后，Token 存入 localStorage，用户信息存入 Pinia
2. 应用初始化时，authStore.checkAuth() 检查 Token 存在性，若存在但 user 为空则调用 fetchUser()
3. 路由守卫根据 isAuthenticated 和 isAdmin 控制页面访问

### 5.2 任务管理模块 (tasks)

**源文件：** [backend/app/api/v1/tasks.py](file:///f:/work_zt/trae_project/taskmanager/backend/app/api/v1/tasks.py)

| API | 方法 | 路径 | 认证 | 日志 | 功能 |
|-----|------|------|------|------|------|
| create_task | POST | /tasks | ✓ | ✓ | 创建任务 |
| get_tasks | GET | /tasks | ✓ | — | 获取任务列表（分页/筛选/排序） |
| get_task | GET | /tasks/:id | ✓ | — | 获取任务详情（含节点树） |
| update_task | PUT | /tasks/:id | ✓ | ✓ | 更新任务 |
| delete_task | DELETE | /tasks/:id | ✓ | ✓ | 删除任务 |
| archive_task | POST | /tasks/:id/archive | ✓ | — | 归档任务 |

**前端页面：**

- [TaskList.vue](file:///f:/work_zt/trae_project/taskmanager/frontend/src/views/tasks/TaskList.vue) — 任务列表，支持筛选/搜索/分页
- [TaskCreate.vue](file:///f:/work_zt/trae_project/taskmanager/frontend/src/views/tasks/TaskCreate.vue) — 创建任务表单
- [TaskDetail.vue](file:///f:/work_zt/trae_project/taskmanager/frontend/src/views/tasks/TaskDetail.vue) — 任务详情，含节点树
- [TaskEdit.vue](file:///f:/work_zt/trae_project/taskmanager/frontend/src/views/tasks/TaskEdit.vue) — 编辑任务表单

**列表查询参数：**

| 参数 | 类型 | 说明 |
|------|------|------|
| status | String | 按状态筛选 |
| priority | String | 按优先级筛选 |
| search | String | 按名称模糊搜索 |
| sort_by | String | 排序字段（created_at/start_date/end_date/priority/progress） |
| sort_order | String | asc/desc |
| page | Integer | 页码 |
| per_page | Integer | 每页数量（默认 20） |
| archived | String | 'true' 查看已归档 |

### 5.3 节点管理模块 (nodes)

**源文件：** [backend/app/api/v1/nodes.py](file:///f:/work_zt/trae_project/taskmanager/backend/app/api/v1/nodes.py)

| API | 方法 | 路径 | 认证 | 日志 | 功能 |
|-----|------|------|------|------|------|
| create_node | POST | /tasks/:id/nodes | ✓ | ✓ | 创建节点 |
| get_nodes | GET | /tasks/:id/nodes | ✓ | — | 获取节点树 |
| update_node | PUT | /tasks/:id/nodes/:nid | ✓ | ✓ | 更新节点 |
| delete_node | DELETE | /tasks/:id/nodes/:nid | ✓ | ✓ | 删除节点（含子节点） |

**前端组件：**

- [NodeItem.vue](file:///f:/work_zt/trae_project/taskmanager/frontend/src/components/NodeItem.vue) — 递归节点组件

**NodeItem 组件功能：**

| 功能 | 交互方式 |
|------|----------|
| 完成切换 | Checkbox 勾选 |
| 编辑 | 弹出对话框（名称/日期/工时/描述/富文本/附件） |
| 添加子节点 | 触发 @addChild 事件，父组件弹出对话框 |
| 删除 | ElMessageBox 确认后删除 |
| 附件上传 | el-upload 组件，支持多文件 |
| 附件删除 | Tag closable |
| 递归渲染 | 自引用渲染 children |

### 5.4 附件管理模块 (attachments)

**源文件：** [backend/app/api/v1/attachments.py](file:///f:/work_zt/trae_project/taskmanager/backend/app/api/v1/attachments.py)

| API | 方法 | 路径 | 功能 |
|-----|------|------|------|
| upload_attachment | POST | /tasks/:id/nodes/:nid/attachments | 上传文件 |
| get_attachments | GET | /tasks/:id/nodes/:nid/attachments | 获取附件列表 |
| delete_attachment | DELETE | /tasks/:id/nodes/:nid/attachments/:aid | 删除附件 |

**文件安全策略：**

- `secure_filename()` 清洗文件名，防止路径遍历
- UUID 重命名防止文件名冲突和信息泄露
- 白名单扩展名：txt, pdf, png, jpg, jpeg, gif, doc, docx, xls, xlsx, zip, rar
- 文件大小限制：16MB（Nginx + Flask 双重限制）
- 文件存储在 Docker Volume `uploads` 中，持久化保存

### 5.5 数据统计模块 (stats)

**源文件：** [backend/app/api/v1/stats.py](file:///f:/work_zt/trae_project/taskmanager/backend/app/api/v1/stats.py)

| API | 方法 | 路径 | 功能 |
|-----|------|------|------|
| daily_stats | GET | /stats/daily?days=30 | 每日完成/创建统计 |
| overview_stats | GET | /stats/overview | 任务概览统计 |
| trend_stats | GET | /stats/trend?period=week | 趋势统计 |

**前端页面：**

- [Stats.vue](file:///f:/work_zt/trae_project/taskmanager/frontend/src/views/Stats.vue) — 数据统计仪表盘

**ECharts 图表：**

| 图表 | 类型 | 数据源 | 交互 |
|------|------|--------|------|
| 任务完成趋势 | 折线图 | /stats/trend | 周/月/季度切换 |
| 每日任务统计 | 柱状图 | /stats/daily | 7/30/90天切换 |
| 优先级分布 | 饼图 | /stats/overview | 静态展示 |

### 5.6 管理员模块 (admin)

**源文件：** [backend/app/api/v1/admin.py](file:///f:/work_zt/trae_project/taskmanager/backend/app/api/v1/admin.py)

| API | 方法 | 路径 | 权限 | 功能 |
|-----|------|------|------|------|
| get_users | GET | /admin/users | admin | 用户列表（分页/搜索） |
| get_user | GET | /admin/users/:id | admin | 用户详情 |
| create_user | POST | /admin/users | admin | 创建用户 |
| update_user | PUT | /admin/users/:id | admin | 更新用户 |
| delete_user | DELETE | /admin/users/:id | admin | 删除用户 |
| get_logs | GET | /admin/logs | admin | 操作日志（分页/筛选） |
| get_log_stats | GET | /admin/logs/stats | admin | 日志统计 |

**前端页面：**

- [Admin.vue](file:///f:/work_zt/trae_project/taskmanager/frontend/src/views/admin/Admin.vue) — 管理首页（统计卡片+快捷操作+最近日志）
- [Users.vue](file:///f:/work_zt/trae_project/taskmanager/frontend/src/views/admin/Users.vue) — 用户管理（CRUD+搜索+分页）
- [Logs.vue](file:///f:/work_zt/trae_project/taskmanager/frontend/src/views/admin/Logs.vue) — 操作日志（筛选+分页）

**日志筛选参数：**

| 参数 | 说明 |
|------|------|
| user_id | 按用户筛选 |
| module | 按模块筛选（tasks/nodes/attachments/users） |
| action | 按操作类型筛选（create/update/delete/query） |
| start_date / end_date | 按时间范围筛选 |

### 5.7 仪表盘模块 (Dashboard)

**源文件：** [frontend/src/views/Dashboard.vue](file:///f:/work_zt/trae_project/taskmanager/frontend/src/views/Dashboard.vue)

**功能组成：**

| 区域 | 内容 | 数据源 |
|------|------|--------|
| 统计卡片 | 总任务/进行中/已完成/逾期 | /stats/overview |
| 最近任务 | 任务列表（名称/进度/优先级/截止日期） | /tasks?per_page=5 |
| 快捷操作 | 创建任务/查看全部/数据统计 | 路由跳转 |
| 逾期任务 | 逾期任务列表 | /tasks?status=overdue |

### 5.8 个人设置模块 (Profile)

**源文件：** [frontend/src/views/Profile.vue](file:///f:/work_zt/trae_project/taskmanager/frontend/src/views/Profile.vue)

**功能：**

- 查看个人信息（用户名、邮箱、角色、注册时间）
- 修改密码（需验证旧密码）

---

## 六、前后端交互机制

### 6.1 API 通信规范

**请求格式：**

```
POST /api/v1/tasks HTTP/1.1
Content-Type: application/json
Authorization: Bearer eyJhbGciOiJIUzI1NiIs...

{"name": "新任务", "priority": "high", "start_date": "2026-05-27T00:00:00"}
```

**响应格式：**

```json
{
  "success": true,
  "message": "操作成功",
  "data": { ... }
}
```

**错误响应：**

```json
{
  "success": false,
  "message": "错误描述",
  "error_code": 400
}
```

### 6.2 HTTP 状态码规范

| 状态码 | 含义 | 使用场景 |
|--------|------|----------|
| 200 | 成功 | GET/PUT 成功 |
| 201 | 创建成功 | POST 成功 |
| 400 | 请求错误 | 参数验证失败 |
| 401 | 未认证 | Token 缺失/过期/无效 |
| 403 | 禁止访问 | 权限不足 |
| 404 | 未找到 | 资源不存在 |
| 409 | 冲突 | 用户名/邮箱已存在 |
| 500 | 服务器错误 | 未捕获异常 |

### 6.3 Axios 拦截器机制

**请求拦截器：**

```javascript
api.interceptors.request.use((config) => {
  const authStore = useAuthStore()
  if (authStore.token) {
    config.headers.Authorization = `Bearer ${authStore.token}`
  }
  return config
})
```

- 每次请求自动注入 Token
- 无需在每个 API 调用中手动添加 headers

**响应拦截器：**

```javascript
api.interceptors.response.use(
  (response) => response.data,     // 自动解包 data
  async (error) => {
    if (error.response?.status === 401 && !originalRequest._retry) {
      // 尝试刷新 Token
      await authStore.refreshAccessToken()
      return api(originalRequest)   // 重试原请求
    }
    return Promise.reject(error)
  }
)
```

- 自动解包响应（`response.data`），Store 直接获取数据
- 401 自动刷新 Token 并重试
- 刷新失败自动登出

### 6.4 Pinia Store 架构

```
stores/
├── auth.js    — 认证状态管理
│   ├── state: token, refreshToken, user
│   ├── getters: isAuthenticated, isAdmin
│   └── actions: login, register, fetchUser, refreshAccessToken, logout, checkAuth
│
└── tasks.js   — 任务状态管理
    ├── state: tasks, currentTask, pagination, loading
    └── actions: fetchTasks, fetchTask, createTask, updateTask, deleteTask,
                 archiveTask, createNode, updateNode, deleteNode, fetchNodes,
                 uploadAttachment, deleteAttachment
```

**Store 与组件的交互模式：**

```
组件 → Store Action → api.js → 后端 API
                                    │
组件 ← Store State ← api.js ← 后端响应
```

组件不直接调用 api.js，而是通过 Store 的 action 间接调用，确保状态一致性。

---

## 七、安全与权限体系

### 7.1 安全层级

```
┌─────────────────────────────────────────┐
│  L1: 网络层 — Docker 网络隔离            │
│  MySQL/Redis 不暴露公网端口              │
├─────────────────────────────────────────┤
│  L2: 传输层 — Nginx 安全头               │
│  X-Frame-Options / X-XSS-Protection     │
│  X-Content-Type-Options / Referrer-Policy│
├─────────────────────────────────────────┤
│  L3: 应用层 — JWT 认证 + RBAC 权限       │
│  @jwt_required + @admin_required         │
├─────────────────────────────────────────┤
│  L4: 数据层 — 密码哈希 + 文件安全        │
│  generate_password_hash + secure_filename│
├─────────────────────────────────────────┤
│  L5: 审计层 — 操作日志记录               │
│  @log_operation 装饰器                   │
└─────────────────────────────────────────┘
```

### 7.2 认证流程安全设计

| 安全措施 | 实现方式 |
|----------|----------|
| 密码加密 | werkzeug generate_password_hash (pbkdf2:sha256) |
| Token 签名 | JWT HS256 算法，密钥从环境变量读取 |
| Token 过期 | access_token 2小时，refresh_token 30天 |
| 账号禁用 | is_active 字段，登录时检查 |
| 密码强度 | 8位+大小写+数字 |
| 邮箱验证 | email_verified 字段（预留） |
| 密码找回 | 不暴露邮箱是否存在 |

### 7.3 权限矩阵

| 操作 | 游客 | 普通用户 | 管理员 |
|------|------|----------|--------|
| 注册/登录 | ✓ | ✓ | ✓ |
| 查看自己的任务 | — | ✓ | ✓ |
| 创建/编辑/删除自己的任务 | — | ✓ | ✓ |
| 查看数据统计 | — | ✓ | ✓ |
| 修改个人密码 | — | ✓ | ✓ |
| 查看所有用户 | — | — | ✓ |
| 创建/编辑/删除用户 | — | — | ✓ |
| 查看操作日志 | — | — | ✓ |
| 访问管理菜单 | — | — | ✓ |

---

## 八、缓存与性能优化

### 8.1 缓存架构

```
Flask-Caching (RedisCache)
  │
  ├── @cache.cached(timeout=60, query_string=True)
  │   应用于：GET /tasks/:id（单个任务查询）
  │   缓存键：包含查询参数
  │   过期时间：60 秒
  │
  └── cache.delete(f'user_tasks_{user_id}')
      应用于：任务/节点写操作后
      清除：用户任务列表缓存
```

### 8.2 缓存策略

| 场景 | 策略 | 原因 |
|------|------|------|
| 单个任务查询 | 缓存 60s | 读取频率高，变更少 |
| 任务列表查询 | 不缓存 | 筛选/排序组合多，缓存命中率低 |
| 统计数据 | 不缓存 | 实时性要求高 |
| 写操作后 | 主动清除 | 保证数据一致性 |

### 8.3 数据库优化

| 优化项 | 实现 | 位置 |
|--------|------|------|
| 索引 | username, email, user_id, task_id, parent_id | Model 定义 |
| 连接池 | pool_size=20, max_overflow=10 | ProductionConfig |
| 连接保活 | pool_pre_ping=True, pool_recycle=1800 | ProductionConfig |
| 慢查询日志 | long_query_time=2 | MySQL command |
| 字符集 | utf8mb4 | 连接参数 + MySQL 配置 |

### 8.4 前端性能优化

| 优化项 | 实现 | 位置 |
|--------|------|------|
| 路由懒加载 | `() => import('@/views/...')` | router/index.js |
| Gzip 压缩 | gzip on, comp_level 6 | nginx.conf |
| 静态资源缓存 | expires 1y, Cache-Control immutable | nginx.conf |
| 组件按需导入 | unplugin-auto-import + unplugin-vue-components | vite.config.js |
| 构建优化 | Vite 代码分割 | 自动 |

---

## 九、关键算法与设计模式

### 9.1 叶子节点进度算法

**算法描述：** 只统计叶子节点（最末端节点）的完成情况来计算任务总进度。

**时间复杂度：** O(n)，n = 任务节点总数

**算法步骤：**

```
输入：task_id
输出：progress (0.0 - 100.0)

1. all_nodes ← 查询 task_id 下所有节点
2. IF all_nodes 为空 THEN
3.     progress ← 0.0
4.     RETURN
5. END IF
6. parent_ids ← {n.parent_id FOR n IN all_nodes IF n.parent_id IS NOT None}
7. leaf_nodes ← [n FOR n IN all_nodes IF n.id NOT IN parent_ids]
8. IF leaf_nodes 为空 THEN
9.     leaf_nodes ← all_nodes   // 边界：所有节点都是父节点
10. END IF
11. completed_count ← COUNT(n FOR n IN leaf_nodes IF n.completed)
12. progress ← ROUND(completed_count / len(leaf_nodes) * 100, 1)
13. IF progress == 100 THEN status ← 'completed'
14. ELIF progress > 0 AND status == 'pending' THEN status ← 'in_progress'
```

### 9.2 树形结构构建算法

**算法描述：** 将扁平的节点列表转换为嵌套的树形结构。

**时间复杂度：** O(n)

**算法步骤：**

```
输入：nodes（扁平列表，按 order 排序）
输出：tree（嵌套树形结构）

1. node_dict ← {n.id: n.to_dict() FOR n IN nodes}
2. tree ← []
3. FOR EACH n IN nodes:
4.     node_data ← node_dict[n.id]
5.     node_data['children'] ← []
6.     IF n.parent_id IS NOT None AND n.parent_id IN node_dict:
7.         node_dict[n.parent_id]['children'].append(node_data)
8.     ELSE:
9.         tree.append(node_data)   // 根节点
10. END FOR
11. RETURN tree
```

### 9.3 装饰器模式（操作日志）

**设计模式：** Python 装饰器模式（AOP 面向切面编程）

**优点：**
- 非侵入式：不修改业务函数内部代码
- 可复用：一个装饰器应用于多个函数
- 可组合：多个装饰器可叠加使用

**应用示例：**

```python
@api_v1.route('/tasks', methods=['POST'])
@jwt_required()                    # 第1层：认证
@log_operation('create', 'tasks')  # 第2层：日志
def create_task():
    # 纯业务逻辑
    pass
```

**执行顺序：** jwt_required → log_operation → create_task → log_operation(后置) → 返回

### 9.4 双 Token 刷新模式

**设计模式：** OAuth 2.0 的 Refresh Token 模式

| Token | 有效期 | 用途 | 存储 |
|-------|--------|------|------|
| access_token | 2 小时 | API 请求认证 | localStorage |
| refresh_token | 30 天 | 刷新 access_token | localStorage |

**优势：**
- 短期 Token 降低被盗用风险
- 长期 Token 避免频繁登录
- 自动刷新对用户透明

---

## 十、模块关联关系图

### 10.1 后端模块依赖

```
app/__init__.py (create_app)
  │
  ├── config.py (配置类)
  │
  ├── models/
  │   ├── user.py    (User, Role, user_roles)
  │   ├── task.py    (Task, TaskNode, Attachment)
  │   └── log.py     (OperationLog)
  │
  ├── api/v1/
  │   ├── __init__.py (Blueprint 注册)
  │   ├── auth.py     → models.user
  │   ├── tasks.py    → models.task, utils.logger
  │   ├── nodes.py    → models.task, utils.logger
  │   ├── attachments.py → models.task
  │   ├── stats.py    → models.task, models.user
  │   └── admin.py    → models.user, models.log, utils.auth
  │
  └── utils/
      ├── auth.py     → models.user (admin_required, permission_required)
      └── logger.py   → models.user, models.log (log_operation)
```

### 10.2 前端模块依赖

```
main.js
  │
  ├── router/index.js
  │   └── stores/auth.js (路由守卫)
  │
  ├── stores/
  │   ├── auth.js    → utils/api.js
  │   └── tasks.js   → utils/api.js
  │
  ├── utils/
  │   └── api.js     → stores/auth.js, router/index.js
  │
  ├── layouts/
  │   └── MainLayout.vue → stores/auth.js
  │
  ├── views/
  │   ├── auth/       → stores/auth.js
  │   ├── tasks/      → stores/tasks.js, components/NodeItem.vue
  │   ├── admin/      → utils/api.js
  │   ├── Dashboard.vue → stores/tasks.js, utils/api.js
  │   ├── Stats.vue    → utils/api.js, vue-echarts
  │   └── Profile.vue  → stores/auth.js, utils/api.js
  │
  └── components/
      └── NodeItem.vue → stores/tasks.js, stores/auth.js (递归组件)
```

### 10.3 前后端 API 映射

| 前端 Store/页面 | 后端 API | 数据流向 |
|-----------------|----------|----------|
| authStore.login() | POST /auth/login | 前端 → 后端 |
| authStore.register() | POST /auth/register | 前端 → 后端 |
| authStore.fetchUser() | GET /auth/me | 后端 → 前端 |
| authStore.refreshAccessToken() | POST /auth/refresh | 前端 ↔ 后端 |
| taskStore.fetchTasks() | GET /tasks | 后端 → 前端 |
| taskStore.createTask() | POST /tasks | 前端 → 后端 |
| taskStore.updateTask() | PUT /tasks/:id | 前端 → 后端 |
| taskStore.deleteTask() | DELETE /tasks/:id | 前端 → 后端 |
| taskStore.fetchNodes() | GET /tasks/:id/nodes | 后端 → 前端 |
| taskStore.createNode() | POST /tasks/:id/nodes | 前端 → 后端 |
| taskStore.updateNode() | PUT /tasks/:id/nodes/:nid | 前端 → 后端 |
| taskStore.deleteNode() | DELETE /tasks/:id/nodes/:nid | 前端 → 后端 |
| taskStore.uploadAttachment() | POST /tasks/:id/nodes/:nid/attachments | 前端 → 后端 |
| Stats.vue | GET /stats/overview, /stats/daily, /stats/trend | 后端 → 前端 |
| Admin Users | GET/POST/PUT/DELETE /admin/users | 双向 |
| Admin Logs | GET /admin/logs | 后端 → 前端 |

### 10.4 数据库表关联

```
users ──1:N──▶ tasks ──1:N──▶ task_nodes ──1:N──▶ attachments
  │                          │
  │                          └──自引用──▶ task_nodes (parent_id)
  │
  ├──M:N──▶ roles (via user_roles)
  │
  └──1:N──▶ operation_logs
```

**级联删除行为：**

| 父记录 | 子记录 | 行为 |
|--------|--------|------|
| User | Task | SQLAlchemy 默认：SET NULL（需注意） |
| Task | TaskNode | lazy='dynamic'，需手动处理 |
| TaskNode | TaskNode (children) | 需手动删除子节点 |
| TaskNode | Attachment | cascade='all, delete-orphan'，自动级联删除 |

---

*本文档基于项目源码深度分析编写，涵盖所有核心工作流程、业务逻辑和功能模块。最后更新：2026-05-27*