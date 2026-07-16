# 开发规范

## 1. 代码风格

### Python (后端)

- 遵循 **PEP 8** 规范
- 缩进：4 空格
- 行宽：不超过 120 字符
- 字符串：优先使用单引号
- 命名规范：

| 类型 | 风格 | 示例 |
|------|------|------|
| 模块/包 | 小写下划线 | `task_node.py` |
| 类名 | 大驼峰 | `TaskNode` |
| 函数/方法 | 小写下划线 | `get_user_by_id` |
| 常量 | 大写下划线 | `MAX_CONTENT_LENGTH` |
| 变量 | 小写下划线 | `user_id` |

### JavaScript/Vue (前端)

- 缩进：2 空格
- 组件使用 `<script setup>` 语法
- 命名规范：

| 类型 | 风格 | 示例 |
|------|------|------|
| 组件文件 | 大驼峰 | `TaskList.vue` |
| 视图文件 | 大驼峰 | `Dashboard.vue` |
| JS 变量 | 小驼峰 | `isLoading` |
| JS 常量 | 大写下划线 | `API_BASE_URL` |
| CSS 类名 | 短横线 | `page-container` |

## 2. Git 规范

### 提交信息格式

```
类型: 简短描述

详细说明（可选）
```

### 类型

| 类型 | 说明 |
|------|------|
| feat | 新功能 |
| fix | Bug 修复 |
| refactor | 代码重构 |
| docs | 文档更新 |
| style | 代码格式调整（不影响逻辑） |
| perf | 性能优化 |
| test | 测试相关 |
| chore | 构建/工具变更 |

### 示例

```
feat: 添加管理员用户管理页面
fix: 修复注册时角色分配失败的问题
refactor: 统一API响应格式
```

### 分支命名

```
feature/功能名称    # 新功能
fix/问题描述        # Bug 修复
refactor/重构描述   # 代码重构
```

## 3. API 开发规范

### 新增 API 步骤

1. 在 `backend/app/models/` 定义数据模型
2. 在 `backend/app/api/v1/` 创建路由文件
3. 在 `backend/app/api/v1/__init__.py` 注册蓝图
4. 添加权限装饰器（`@jwt_required()`, `@admin_required`）
5. 添加操作日志装饰器（`@log_operation`）
6. 在前端 `src/utils/api.js` 无需修改，直接使用 api 对象调用
7. 在前端 `src/stores/` 添加状态管理（如需要）
8. 在前端 `src/views/` 创建页面组件

### 响应格式

所有 API 必须返回统一格式：

```python
# 成功
return jsonify({
    'success': True,
    'message': '操作成功',
    'data': { ... }
}), 200

# 失败
return jsonify({
    'success': False,
    'message': '错误描述',
    'error_code': 400
}), 400
```

### 权限控制

```python
# 需要登录
@jwt_required()

# 需要管理员
@admin_required

# 记录操作日志
@log_operation('create', 'tasks')  # (action, module)
```

## 4. 前端开发规范

### 新增页面步骤

1. 在 `src/views/` 创建 Vue 组件
2. 在 `src/router/index.js` 添加路由
3. 添加 `meta: { requiresAuth: true }` 或 `meta: { requiresAdmin: true }`
4. 如需管理员菜单，在 `MainLayout.vue` 添加菜单项（加 `v-if="authStore.isAdmin"`）

### 状态管理

- 认证相关：`src/stores/auth.js`
- 任务相关：`src/stores/tasks.js`
- 新增领域：创建新的 store 文件

### 组件规范

```vue
<template>
  <!-- 模板内容 -->
</template>

<script setup>
// 使用 Composition API + script setup
import { ref, computed, onMounted } from 'vue'

// 响应式数据
const loading = ref(false)

// 计算属性
const isReady = computed(() => !loading.value)

// 生命周期
onMounted(() => {
  fetchData()
})
</script>

<style lang="scss" scoped>
// 使用 scoped 样式，避免全局污染
</style>
```

## 5. 安全规范

- 密码使用 `werkzeug.security` 哈希存储，禁止明文
- JWT Token 设置合理过期时间
- 文件上传校验类型和大小（最大 16MB）
- CORS 配置生产环境限制域名
- 管理员操作必须记录审计日志
- 敏感配置通过环境变量注入，不硬编码

## 6. 测试规范

### 后端测试

```bash
cd backend
python -m pytest tests/ -v
```

### 前端测试

```bash
cd frontend
npm run test
```

### 测试覆盖

- API 接口：每个端点至少一个正向测试和一个异常测试
- 权限控制：验证未授权访问返回 401/403
- 数据校验：验证无效输入返回 400
