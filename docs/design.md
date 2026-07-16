# 设计文档

## 1. 系统架构

```
┌─────────────┐     ┌─────────────┐     ┌─────────────┐
│   Browser    │────▶│   Nginx     │────▶│   Flask     │
│  (Vue 3 SPA) │◀────│  (反向代理)  │◀────│  (REST API) │
└─────────────┘     └─────────────┘     └──────┬──────┘
                                               │
                                    ┌──────────┼──────────┐
                                    ▼          ▼          ▼
                              ┌─────────┐ ┌────────┐ ┌───────┐
                              │ SQLite/ │ │ Redis  │ │ 文件  │
                              │PostgreSQL│ │(缓存)  │ │ 存储  │
                              └─────────┘ └────────┘ └───────┘
```

### 前后端分离

- **前端**：Vue 3 SPA，通过 Axios 调用后端 API
- **后端**：Flask REST API，返回 JSON 数据
- **通信**：HTTP/HTTPS，JWT Token 认证

## 2. 认证流程

```
┌────────┐    POST /auth/login     ┌────────┐
│ Client │ ──────────────────────▶ │ Server │
│        │ ◀────────────────────── │        │
│        │  { access_token,        │        │
│        │    refresh_token }      │        │
└────────┘                         └────────┘
     │
     │  GET /api/v1/tasks
     │  Authorization: Bearer <access_token>
     ▼
┌────────┐                         ┌────────┐
│ Client │ ──────────────────────▶ │ Server │
│        │ ◀────────────────────── │        │
│        │  { data }               │        │
└────────┘                         └────────┘
```

- Access Token 有效期 2 小时
- Refresh Token 有效期 30 天
- Token 过期自动刷新，刷新失败跳转登录页

## 3. 权限控制

### 后端

```python
# 管理员装饰器
@admin_required    # 验证 JWT + 检查 is_admin

# 操作日志装饰器
@log_operation('create', 'tasks')  # 自动记录操作
```

### 前端

```javascript
// 路由守卫
meta: { requiresAdmin: true }  // 非管理员重定向到首页

// 条件渲染
v-if="authStore.isAdmin"       # 仅管理员显示
```

## 4. 数据库设计

### ER 关系

```
User ──M:N── Role
  │
  │ 1:N
  ▼
Task ──1:N── TaskNode ──1:N── Attachment
                │
                │ 自引用
                ▼
            TaskNode (parent)
```

### 索引策略

| 表 | 索引字段 | 类型 |
|----|----------|------|
| users | username, email | 唯一索引 |
| tasks | user_id | 普通索引 |
| task_nodes | task_id, parent_id | 普通索引 |
| attachments | node_id | 普通索引 |
| operation_logs | user_id, created_at | 普通索引 |

## 5. API 设计规范

### 请求格式

- Content-Type: `application/json`
- 认证: `Authorization: Bearer <token>`

### 响应格式

```json
{
  "success": true,
  "message": "操作成功",
  "data": { ... }
}
```

### 错误响应

```json
{
  "success": false,
  "message": "错误描述",
  "error_code": 400
}
```

### HTTP 状态码

| 状态码 | 含义 |
|--------|------|
| 200 | 成功 |
| 201 | 创建成功 |
| 400 | 请求参数错误 |
| 401 | 未认证 |
| 403 | 权限不足 |
| 404 | 资源不存在 |
| 409 | 资源冲突 |
| 500 | 服务器内部错误 |

## 6. 部署架构

### Docker Compose

```
┌──────────────────────────────────────────┐
│              Docker Network              │
│                                          │
│  ┌──────────┐  ┌──────────┐             │
│  │ Frontend │  │ Backend  │             │
│  │ (Nginx)  │─▶│ (Gunicorn│             │
│  │ :80      │  │ :5000)   │             │
│  └──────────┘  └────┬─────┘             │
│                     │                    │
│              ┌──────┼──────┐             │
│              ▼      ▼      ▼             │
│         ┌───────┐ ┌─────┐               │
│         │  PG   │ │Redis│               │
│         │ :5432 │ │:6379│               │
│         └───────┘ └─────┘               │
└──────────────────────────────────────────┘
```

- Frontend: Nginx 托管静态文件 + 反向代理 API
- Backend: Gunicorn 4 Worker
- Database: PostgreSQL 15
- Cache: Redis 7
