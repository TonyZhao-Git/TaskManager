# 需求说明文档

## 1. 项目背景

企业日常工作中，任务管理是核心协作环节。传统方式依赖邮件、即时通讯工具追踪任务，存在信息分散、进度不透明、难以量化等问题。TaskManager 旨在提供一个集中化的任务管理平台，实现任务的全生命周期管理。

## 2. 目标用户

| 角色 | 使用场景 |
|------|----------|
| 管理员 | 管理平台用户、查看操作日志、系统配置 |
| 普通用户 | 创建和管理个人任务、追踪工作进度 |

## 3. 功能需求

### 3.1 用户认证系统

| 功能 | 描述 | 优先级 |
|------|------|--------|
| 用户注册 | 用户名 + 邮箱 + 密码注册，密码需含大小写字母和数字 | P0 |
| 用户登录 | 支持用户名或邮箱登录，JWT 认证 | P0 |
| 密码修改 | 需验证旧密码 | P0 |
| 密码找回 | 通过邮箱发送重置链接 | P1 |
| Token 刷新 | Access Token 过期后通过 Refresh Token 刷新 | P0 |

### 3.2 任务管理

| 功能 | 描述 | 优先级 |
|------|------|--------|
| 创建任务 | 名称、描述、优先级、起止日期 | P0 |
| 编辑任务 | 修改任务属性 | P0 |
| 删除任务 | 删除任务及其所有节点和附件 | P0 |
| 归档任务 | 将已完成任务归档，不显示在主列表 | P1 |
| 任务列表 | 分页、按状态/优先级筛选、搜索、排序 | P0 |
| 任务详情 | 显示节点树、附件、进度 | P0 |

### 3.3 节点系统

| 功能 | 描述 | 优先级 |
|------|------|--------|
| 创建节点 | 支持父子层级，树形结构 | P0 |
| 编辑节点 | 名称、描述、富文本内容、工时 | P0 |
| 完成节点 | 标记完成，自动更新任务进度 | P0 |
| 删除节点 | 级联删除子节点 | P0 |
| 附件上传 | 节点关联文件上传 | P1 |

### 3.4 数据统计

| 功能 | 描述 | 优先级 |
|------|------|--------|
| 任务概览 | 总数、完成数、进行中、逾期、工时 | P0 |
| 每日统计 | 每日完成节点数和创建任务数折线图 | P1 |
| 趋势分析 | 周/月/季度完成趋势和工时趋势 | P1 |

### 3.5 管理员功能

| 功能 | 描述 | 优先级 |
|------|------|--------|
| 用户管理 | 查看、创建、编辑、删除用户 | P0 |
| 角色管理 | 查看、创建、删除角色 | P1 |
| 操作日志 | 查看所有数据操作记录，支持筛选 | P0 |
| 日志统计 | 按模块/操作类型统计 | P1 |

## 4. 非功能需求

| 需求 | 指标 |
|------|------|
| 响应时间 | API 平均响应 < 200ms |
| 并发能力 | 支持 100 并发用户 |
| 可用性 | 99.9% |
| 安全性 | JWT 认证、密码哈希、CORS、文件类型校验 |
| 兼容性 | Chrome/Firefox/Safari/Edge 最新版，移动端自适应 |
| 可维护性 | 模块化架构、RESTful API、操作日志审计 |

## 5. 数据模型

### 用户 (User)
- id, username, email, password_hash, is_active, email_verified, last_login, created_at, updated_at
- 多对多关联 Role

### 角色 (Role)
- id, name, description, created_at
- 多对多关联 User

### 任务 (Task)
- id, name, description, status, priority, progress, start_date, end_date, user_id, created_at, updated_at

### 节点 (TaskNode)
- id, name, description, content, completed, completed_at, planned_date, work_hours, order, task_id, parent_id, created_at, updated_at

### 附件 (Attachment)
- id, filename, file_path, file_size, node_id, created_at

### 操作日志 (OperationLog)
- id, user_id, username, action, module, target_id, target_name, ip_address, user_agent, request_data, response_data, success, error_message, created_at
