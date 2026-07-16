# TaskManager 初学者学习实践指南

> 从零开始，一步步把项目变成"你自己的"

---

## 写在前面

这份指南不是让你"看懂"项目，而是让你"动手改造"项目。每个阶段都有明确的任务，你写下的每一行代码都会真实地改变这个应用。完成全部 6 个阶段后，你将拥有一个从需求到部署都由你参与的项目——这就是"我自己开发的"成就感来源。

**学习原则：**

- 先跑起来，再理解为什么
- 先模仿，再创新
- 每完成一个任务，立刻运行验证
- 遇到报错不要慌，报错是程序员最好的老师

---

## 阶段一：环境搭建与项目运行

**目标：** 在你的电脑上把项目跑起来，亲眼看到页面

**预计时间：** 1-2 天

### 任务 1.1：安装必要软件

你需要安装以下软件（如果已安装可跳过）：

| 软件 | 用途 | 下载地址 |
|------|------|----------|
| Python 3.11+ | 运行后端代码 | https://www.python.org/downloads/ |
| Node.js 20+ | 运行前端代码 | https://nodejs.org/ （选 LTS 版本） |
| VS Code | 代码编辑器 | https://code.visualstudio.com/ |
| Git | 版本管理 | https://git-scm.com/downloads |

**验证安装：** 打开终端（Windows 按 Win+R 输入 cmd），逐行输入：

```bash
python --version    # 应显示 Python 3.11.x
node --version      # 应显示 v20.x.x
npm --version       # 应显示 10.x.x
git --version       # 应显示 git version 2.x.x
```

### 任务 1.2：用 VS Code 打开项目

1. 打开 VS Code
2. 菜单 → 文件 → 打开文件夹 → 选择 `f:\work_zt\trae_project\taskmanager`
3. 左侧文件浏览器中你应该看到 `backend` 和 `frontend` 两个文件夹

### 任务 1.3：启动后端

在 VS Code 中打开终端（菜单 → 终端 → 新建终端），执行：

```bash
cd backend
pip install -r requirements.txt
python run.py
```

当你看到类似以下输出时，说明后端启动成功：

```
 * Running on http://127.0.0.1:5000
```

**知识讲解：** `pip install -r requirements.txt` 的作用是安装项目所有依赖库。`python run.py` 启动了 Flask 开发服务器，监听 5000 端口。

### 任务 1.4：启动前端

再打开一个新终端（点击终端面板右上角的 "+" 号），执行：

```bash
cd frontend
npm install
npm run dev
```

当你看到类似以下输出时，说明前端启动成功：

```
  Local: http://localhost:5173/
```

### 任务 1.5：访问应用

在浏览器中打开 `http://localhost:5173/`，你应该看到登录页面。

**尝试注册一个账号并登录。**

### ✅ 阶段一成果验证

- [ ] 后端在 http://localhost:5000 运行
- [ ] 前端在 http://localhost:5173 运行
- [ ] 能注册新用户
- [ ] 能登录并看到仪表盘

---

## 阶段二：读懂项目结构

**目标：** 理解项目的文件组织方式，知道"改哪个文件能达到什么效果"

**预计时间：** 2-3 天

### 任务 2.1：认识后端目录结构

在 VS Code 中展开 `backend` 文件夹，对照下表理解每个文件的作用：

```
backend/
├── run.py                    ← 入口文件，启动 Flask 应用
├── requirements.txt          ← 依赖清单，列出所有需要安装的库
├── app/
│   ├── __init__.py           ← 应用工厂，创建和配置 Flask 实例
│   ├── config.py             ← 配置文件，数据库地址、密钥等
│   ├── models/               ← 数据模型，定义数据库表结构
│   │   ├── user.py           ← 用户表、角色表
│   │   ├── task.py           ← 任务表、节点表、附件表
│   │   └── log.py            ← 操作日志表
│   ├── api/
│   │   └── v1/               ← API 接口，处理前端发来的请求
│   │       ├── __init__.py   ← 注册所有 API 路由
│   │       ├── auth.py       ← 注册、登录、修改密码
│   │       ├── tasks.py      ← 任务的增删改查
│   │       ├── nodes.py      ← 节点的增删改查
│   │       ├── attachments.py← 附件上传下载
│   │       ├── stats.py      ← 数据统计
│   │       └── admin.py      ← 管理员功能
│   └── utils/                ← 工具函数
│       ├── auth.py           ← 权限检查装饰器
│       └── logger.py         ← 操作日志装饰器
```

**核心认知：** 后端的本质就是"接收请求 → 操作数据库 → 返回结果"。

### 任务 2.2：认识前端目录结构

展开 `frontend` 文件夹：

```
frontend/
├── package.json              ← 前端依赖清单和脚本命令
├── vite.config.js            ← Vite 构建配置
├── index.html                ← 网页入口
├── src/
│   ├── main.js               ← JS 入口，创建 Vue 应用
│   ├── App.vue               ← 根组件
│   ├── router/
│   │   └── index.js          ← 路由配置，哪个网址显示哪个页面
│   ├── stores/               ← 状态管理，存储全局数据
│   │   ├── auth.js           ← 用户登录状态
│   │   └── tasks.js          ← 任务数据
│   ├── utils/
│   │   └── api.js            ← HTTP 请求封装
│   ├── layouts/
│   │   └── MainLayout.vue    ← 主布局（侧边栏+内容区）
│   ├── views/                ← 页面组件
│   │   ├── auth/             ← 登录、注册页面
│   │   ├── tasks/            ← 任务相关页面
│   │   ├── admin/            ← 管理员页面
│   │   ├── Dashboard.vue     ← 仪表盘
│   │   ├── Stats.vue         ← 数据统计
│   │   └── Profile.vue       ← 个人设置
│   └── components/
│       └── NodeItem.vue      ← 节点组件（递归）
```

**核心认知：** 前端的本质就是"用户操作 → 调用 API → 更新页面显示"。

### 任务 2.3：跟踪一次完整的请求

用浏览器打开应用，按 F12 打开开发者工具，切换到 Network（网络）标签。

1. 在登录页面输入用户名和密码，点击登录
2. 在 Network 中找到 `login` 请求
3. 点击它，查看：
   - **Headers**：请求地址是 `POST /api/v1/auth/login`
   - **Payload**：你输入的用户名和密码
   - **Response**：后端返回的 Token 和用户信息

**这就是前后端交互的全过程：前端发数据 → 后端处理 → 返回结果。**

### 任务 2.4：读懂一个 API 的代码

打开 [backend/app/api/v1/auth.py](file:///f:/work_zt/trae_project/taskmanager/backend/app/api/v1/auth.py)，找到 `login` 函数，逐行阅读并对照以下注释理解：

```python
@api_v1.route('/auth/login', methods=['POST'])   # 定义路由：POST /api/v1/auth/login
def login():
    data = request.get_json()                     # 获取前端发来的 JSON 数据
    login_name = data.get('username', '').strip() # 取出用户名，去掉空格
    password = data.get('password', '')            # 取出密码

    # 在数据库中查找用户（支持用户名或邮箱登录）
    user = User.query.filter(
        (User.username == login_name) | (User.email == login_name)
    ).first()

    if not user or not user.check_password(password):  # 验证密码
        return jsonify({'success': False, 'message': '用户名或密码错误'}), 401

    # 生成 JWT Token
    access_token = create_access_token(identity=str(user.id))
    refresh_token = create_refresh_token(identity=str(user.id))

    # 返回 Token 和用户信息
    return jsonify({
        'success': True,
        'data': {
            'user': user.to_dict(),
            'access_token': access_token,
            'refresh_token': refresh_token
        }
    })
```

### ✅ 阶段二成果验证

- [ ] 能说出后端 `api/v1/` 下每个文件负责什么功能
- [ ] 能说出前端 `views/` 下每个文件对应什么页面
- [ ] 能用浏览器开发者工具跟踪一次 API 请求
- [ ] 能读懂 `login` 函数的每一行代码

---

## 阶段三：第一次代码修改——给项目加上你的印记

**目标：** 完成你的第一次代码修改，看到自己的改动生效

**预计时间：** 1-2 天

### 任务 3.1：修改应用标题

打开 [frontend/index.html](file:///f:/work_zt/trae_project/taskmanager/frontend/index.html)，找到 `<title>` 标签：

```html
<title>TaskManager</title>
```

改成你想要的名字，比如：

```html
<title>我的任务管家</title>
```

保存文件，浏览器会自动刷新，看看标签页的标题是不是变了。

### 任务 3.2：修改侧边栏的 Logo 文字

打开 [frontend/src/layouts/MainLayout.vue](file:///f:/work_zt/trae_project/taskmanager/frontend/src/layouts/MainLayout.vue)，找到：

```html
<h2 v-if="!isCollapse" class="logo-text">任务管理</h2>
<span v-else class="logo-icon">TM</span>
```

改成：

```html
<h2 v-if="!isCollapse" class="logo-text">我的任务管家</h2>
<span v-else class="logo-icon">我</span>
```

同样找到移动端顶部栏的：

```html
<span class="logo-text">任务管理</span>
```

也改成你的名字。保存后刷新浏览器，侧边栏和手机端顶栏的文字都变了。

### 任务 3.3：给仪表盘添加一句欢迎语

打开 [frontend/src/views/Dashboard.vue](file:///f:/work_zt/trae_project/taskmanager/frontend/src/views/Dashboard.vue)，找到：

```html
<h2 class="page-title">仪表盘</h2>
```

在它下面加一行：

```html
<h2 class="page-title">仪表盘</h2>
<p style="color: #909399; margin-top: -10px; margin-bottom: 16px;">欢迎回来，{{ authStore.user?.username }}！今天也要加油哦 💪</p>
```

你需要在 `<script setup>` 部分导入 authStore（如果还没有的话）：

```javascript
import { useAuthStore } from '@/stores/auth'
const authStore = useAuthStore()
```

保存后刷新，仪表盘会显示"欢迎回来，你的用户名！今天也要加油哦"。

### 任务 3.4：修改注册页面的密码提示

打开 [backend/app/api/v1/auth.py](file:///f:/work_zt/trae_project/taskmanager/backend/app/api/v1/auth.py)，找到 `validate_password` 函数：

```python
def validate_password(password):
    if len(password) < 8:
        return False, '密码长度至少8位'
    if not re.search(r'[A-Z]', password):
        return False, '密码需包含大写字母'
    if not re.search(r'[a-z]', password):
        return False, '密码需包含小写字母'
    if not re.search(r'[0-9]', password):
        return False, '密码需包含数字'
    return True, ''
```

把提示文字改成你喜欢的风格：

```python
def validate_password(password):
    if len(password) < 8:
        return False, '密码太短啦，至少需要8个字符哦'
    if not re.search(r'[A-Z]', password):
        return False, '密码里需要至少一个大写字母，比如 A'
    if not re.search(r'[a-z]', password):
        return False, '密码里需要至少一个小写字母，比如 a'
    if not re.search(r'[0-9]', password):
        return False, '密码里需要至少一个数字，比如 1'
    return True, ''
```

保存后重启后端（在终端按 Ctrl+C 再运行 `python run.py`），然后尝试注册一个密码不符合要求的账号，看看提示是不是变了。

### ✅ 阶段三成果验证

- [ ] 浏览器标签页标题已修改
- [ ] 侧边栏 Logo 文字已修改
- [ ] 仪表盘显示个性化欢迎语
- [ ] 注册时密码提示语已修改

---

## 阶段四：实现一个完整的新功能——任务标签系统

**目标：** 从需求分析到前后端实现，完整地开发一个新功能

**预计时间：** 5-7 天

这是整个学习方案中最核心的阶段。你将独立实现"任务标签"功能——用户可以给任务添加彩色标签（如"工作""学习""生活"），方便分类管理。

### 第一步：需求分析（0.5 天）

**什么是需求分析？** 就是在写代码之前，先想清楚"这个功能要做什么"。

**任务标签功能需求：**

1. 用户可以创建标签（名称 + 颜色）
2. 用户可以给任务添加/移除标签
3. 一个任务可以有多个标签
4. 任务列表页可以按标签筛选
5. 标签属于用户私有，不同用户的标签互不可见

**数据设计：** 需要两张新表 + 一张关联表

```
tags 表：
  id          - 标签ID
  name        - 标签名称（如"工作"）
  color       - 标签颜色（如"#409EFF"）
  user_id     - 所属用户

task_tags 关联表：
  task_id     - 任务ID
  tag_id      - 标签ID
```

### 第二步：创建数据模型（1 天）

打开 [backend/app/models/](file:///f:/work_zt/trae_project/taskmanager/backend/app/models/) 文件夹，新建文件 `tag.py`：

```python
from app import db
from datetime import datetime


task_tags = db.Table(
    'task_tags',
    db.Column('task_id', db.Integer, db.ForeignKey('tasks.id'), primary_key=True),
    db.Column('tag_id', db.Integer, db.ForeignKey('tags.id'), primary_key=True)
)


class Tag(db.Model):
    __tablename__ = 'tags'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), nullable=False)
    color = db.Column(db.String(7), default='#409EFF')
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'color': self.color,
            'user_id': self.user_id,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }
```

**知识讲解：**

- `db.Table` 创建多对多关联表，一个任务可以有多个标签，一个标签可以属于多个任务
- `db.ForeignKey` 定义外键，建立表与表之间的关联
- `nullable=False` 表示这个字段不能为空
- `index=True` 为这个字段创建索引，加快查询速度
- `to_dict()` 方法把数据库对象转换成 JSON 格式，方便返回给前端

然后在 [backend/app/models/task.py](file:///f:/work_zt/trae_project/taskmanager/backend/app/models/task.py) 的 `Task` 类中添加标签关联：

```python
from app.models.tag import task_tags

class Task(db.Model):
    # ... 已有字段 ...
    tags = db.relationship('Tag', secondary=task_tags, backref=db.backref('tasks', lazy='dynamic'))
```

同时在 `Task.to_dict()` 方法中添加标签信息：

```python
def to_dict(self, include_nodes=False):
    data = {
        # ... 已有字段 ...
        'tags': [t.to_dict() for t in self.tags],
    }
    # ... 后续代码不变 ...
```

### 第三步：创建 API 接口（1.5 天）

在 [backend/app/api/v1/](file:///f:/work_zt/trae_project/taskmanager/backend/app/api/v1/) 文件夹下新建 `tags.py`：

```python
from app.api.v1 import api_v1
from app.models.tag import Tag
from app.models.task import Task
from app import db, cache
from app.utils.logger import log_operation
from flask import request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity


@api_v1.route('/tags', methods=['POST'])
@jwt_required()
@log_operation('create', 'tags')
def create_tag():
    user_id = int(get_jwt_identity())
    data = request.get_json()

    name = data.get('name', '').strip()
    color = data.get('color', '#409EFF')

    if not name:
        return jsonify({'success': False, 'message': '标签名称不能为空'}), 400

    if Tag.query.filter_by(user_id=user_id, name=name).first():
        return jsonify({'success': False, 'message': '标签名称已存在'}), 409

    tag = Tag(name=name, color=color, user_id=user_id)
    db.session.add(tag)
    db.session.commit()

    return jsonify({'success': True, 'message': '标签创建成功', 'data': tag.to_dict()}), 201


@api_v1.route('/tags', methods=['GET'])
@jwt_required()
def get_tags():
    user_id = int(get_jwt_identity())
    tags = Tag.query.filter_by(user_id=user_id).order_by(Tag.created_at).all()
    return jsonify({'success': True, 'data': [t.to_dict() for t in tags]})


@api_v1.route('/tags/<int:tag_id>', methods=['PUT'])
@jwt_required()
@log_operation('update', 'tags')
def update_tag(tag_id):
    user_id = int(get_jwt_identity())
    tag = Tag.query.filter_by(id=tag_id, user_id=user_id).first()
    if not tag:
        return jsonify({'success': False, 'message': '标签不存在'}), 404

    data = request.get_json()
    if 'name' in data:
        tag.name = data['name'].strip()
    if 'color' in data:
        tag.color = data['color']

    db.session.commit()
    return jsonify({'success': True, 'message': '标签更新成功', 'data': tag.to_dict()})


@api_v1.route('/tags/<int:tag_id>', methods=['DELETE'])
@jwt_required()
@log_operation('delete', 'tags')
def delete_tag(tag_id):
    user_id = int(get_jwt_identity())
    tag = Tag.query.filter_by(id=tag_id, user_id=user_id).first()
    if not tag:
        return jsonify({'success': False, 'message': '标签不存在'}), 404

    db.session.delete(tag)
    db.session.commit()
    return jsonify({'success': True, 'message': '标签删除成功'})


@api_v1.route('/tasks/<int:task_id>/tags', methods=['POST'])
@jwt_required()
def add_tag_to_task(task_id):
    user_id = int(get_jwt_identity())
    task = Task.query.filter_by(id=task_id, user_id=user_id).first()
    if not task:
        return jsonify({'success': False, 'message': '任务不存在'}), 404

    data = request.get_json()
    tag_id = data.get('tag_id')
    tag = Tag.query.filter_by(id=tag_id, user_id=user_id).first()
    if not tag:
        return jsonify({'success': False, 'message': '标签不存在'}), 404

    if tag in task.tags:
        return jsonify({'success': False, 'message': '标签已添加'}), 409

    task.tags.append(tag)
    db.session.commit()
    cache.delete(f'user_tasks_{user_id}')
    return jsonify({'success': True, 'message': '标签添加成功'})


@api_v1.route('/tasks/<int:task_id>/tags/<int:tag_id>', methods=['DELETE'])
@jwt_required()
def remove_tag_from_task(task_id, tag_id):
    user_id = int(get_jwt_identity())
    task = Task.query.filter_by(id=task_id, user_id=user_id).first()
    if not task:
        return jsonify({'success': False, 'message': '任务不存在'}), 404

    tag = Tag.query.filter_by(id=tag_id, user_id=user_id).first()
    if not tag:
        return jsonify({'success': False, 'message': '标签不存在'}), 404

    if tag in task.tags:
        task.tags.remove(tag)
        db.session.commit()
        cache.delete(f'user_tasks_{user_id}')

    return jsonify({'success': True, 'message': '标签移除成功'})
```

**知识讲解：**

- `@jwt_required()` 确保只有登录用户才能访问
- `get_jwt_identity()` 获取当前登录用户的 ID
- `request.get_json()` 获取前端发来的 JSON 数据
- `jsonify()` 把 Python 字典转成 JSON 响应
- 每个接口都检查 `user_id`，确保用户只能操作自己的数据

然后在 [backend/app/api/v1/__init__.py](file:///f:/work_zt/trae_project/taskmanager/backend/app/api/v1/__init__.py) 中注册新模块：

```python
from app.api.v1 import auth, tasks, nodes, attachments, stats, admin, tags  # 添加 tags
```

### 第四步：初始化数据库表（0.5 天）

在终端中执行：

```bash
cd backend
python -c "from app import create_app, db; from app.models.tag import Tag; app = create_app(); app.app_context().push(); db.create_all(); print('标签表创建成功')"
```

**验证：** 启动后端后，用浏览器或 Postman 测试：

```
POST http://localhost:5000/api/v1/tags
Headers: Authorization: Bearer <你的token>
Body: {"name": "工作", "color": "#409EFF"}
```

如果返回 `{"success": true, "data": {...}}`，说明 API 工作正常。

### 第五步：创建前端标签管理 Store（0.5 天）

在 [frontend/src/stores/](file:///f:/work_zt/trae_project/taskmanager/frontend/src/stores/) 下新建 `tags.js`：

```javascript
import { defineStore } from 'pinia'
import { ref } from 'vue'
import api from '@/utils/api'

export const useTagStore = defineStore('tags', () => {
  const tags = ref([])
  const loading = ref(false)

  async function fetchTags() {
    loading.value = true
    try {
      const data = await api.get('/tags')
      tags.value = data.data
    } finally {
      loading.value = false
    }
  }

  async function createTag(tagData) {
    const data = await api.post('/tags', tagData)
    tags.value.push(data.data)
    return data.data
  }

  async function updateTag(tagId, tagData) {
    const data = await api.put(`/tags/${tagId}`, tagData)
    const index = tags.value.findIndex(t => t.id === tagId)
    if (index !== -1) tags.value[index] = data.data
    return data.data
  }

  async function deleteTag(tagId) {
    await api.delete(`/tags/${tagId}`)
    tags.value = tags.value.filter(t => t.id !== tagId)
  }

  async function addTagToTask(taskId, tagId) {
    await api.post(`/tasks/${taskId}/tags`, { tag_id: tagId })
  }

  async function removeTagFromTask(taskId, tagId) {
    await api.delete(`/tasks/${taskId}/tags/${tagId}`)
  }

  return {
    tags, loading,
    fetchTags, createTag, updateTag, deleteTag,
    addTagToTask, removeTagFromTask
  }
})
```

### 第六步：在任务列表页显示标签（1 天）

打开 [frontend/src/views/tasks/TaskList.vue](file:///f:/work_zt/trae_project/taskmanager/frontend/src/views/tasks/TaskList.vue)，在任务卡片的 meta 区域添加标签显示。

找到 `<div class="task-meta">` 部分，在里面添加：

```html
<div class="task-meta">
  <!-- 已有的状态、优先级标签 -->
  <el-tag :type="statusType(task.status)" size="small">{{ statusLabel(task.status) }}</el-tag>
  <el-tag :type="priorityType(task.priority)" size="small">{{ priorityLabel(task.priority) }}</el-tag>
  <!-- 新增：任务标签 -->
  <el-tag
    v-for="tag in task.tags"
    :key="tag.id"
    size="small"
    :color="tag.color"
    style="color: white; border: none;"
  >
    {{ tag.name }}
  </el-tag>
  <!-- 已有的日期 -->
  <span v-if="task.end_date" class="task-date" :class="{ overdue: isOverdue(task) }">
    <el-icon><Clock /></el-icon> {{ formatDate(task.end_date) }}
  </span>
</div>
```

### 第七步：在任务详情页添加标签管理（1 天）

打开 [frontend/src/views/tasks/TaskDetail.vue](file:///f:/work_zt/trae_project/taskmanager/frontend/src/views/tasks/TaskDetail.vue)，在任务信息卡片中添加标签管理区域。

在 `<el-descriptions>` 组件后面添加：

```html
<div class="tag-section" style="margin-top: 16px;">
  <h4>标签</h4>
  <div style="display: flex; flex-wrap: wrap; gap: 8px; align-items: center;">
    <el-tag
      v-for="tag in task.tags"
      :key="tag.id"
      :closable="true"
      @close="handleRemoveTag(tag.id)"
      :color="tag.color"
      style="color: white; border: none;"
    >
      {{ tag.name }}
    </el-tag>
    <el-dropdown @command="handleAddTag" trigger="click">
      <el-button size="small" type="primary" plain>
        <el-icon><Plus /></el-icon> 添加标签
      </el-button>
      <template #dropdown>
        <el-dropdown-menu>
          <el-dropdown-item
            v-for="tag in availableTags"
            :key="tag.id"
            :command="tag.id"
          >
            <span :style="{ color: tag.color }">●</span> {{ tag.name }}
          </el-dropdown-item>
          <el-dropdown-item divided command="new">+ 新建标签</el-dropdown-item>
        </el-dropdown-menu>
      </template>
    </el-dropdown>
  </div>
</div>
```

在 `<script setup>` 中添加：

```javascript
import { useTagStore } from '@/stores/tags'

const tagStore = useTagStore()
onMounted(() => { tagStore.fetchTags() })

const availableTags = computed(() => {
  if (!task.value) return []
  const taskTagIds = task.value.tags.map(t => t.id)
  return tagStore.tags.filter(t => !taskTagIds.includes(t.id))
})

async function handleAddTag(tagId) {
  if (tagId === 'new') {
    // 弹出新建标签对话框（可以简化为 prompt）
    const name = prompt('请输入标签名称：')
    if (!name) return
    const colors = ['#409EFF', '#67C23A', '#E6A23C', '#F56C6C', '#909399', '#9B59B6']
    const color = colors[Math.floor(Math.random() * colors.length)]
    const newTag = await tagStore.createTag({ name, color })
    await tagStore.addTagToTask(task.value.id, newTag.id)
  } else {
    await tagStore.addTagToTask(task.value.id, tagId)
  }
  refreshTask()
}

async function handleRemoveTag(tagId) {
  await tagStore.removeTagFromTask(task.value.id, tagId)
  refreshTask()
}
```

### 第八步：测试你的新功能（0.5 天）

1. 创建几个标签："工作"（蓝色）、"学习"（绿色）、"生活"（橙色）
2. 给不同任务添加不同标签
3. 在任务列表页确认标签正确显示
4. 在任务详情页添加和移除标签
5. 删除一个标签，确认关联也正确移除

### ✅ 阶段四成果验证

- [ ] 能通过 API 创建、查询、更新、删除标签
- [ ] 能给任务添加和移除标签
- [ ] 任务列表页显示标签
- [ ] 任务详情页可以管理标签
- [ ] 不同用户的标签互相隔离

---

## 阶段五：优化与测试

**目标：** 学会测试和优化，让功能更完善

**预计时间：** 3-5 天

### 任务 5.1：给标签 API 添加参数验证

回顾你在阶段四写的 `tags.py`，检查以下场景：

- 创建标签时，名称是否限制长度？（建议 2-20 字符）
- 颜色值是否合法？（应该是 # 开头的 6 位十六进制）
- 更新标签时，是否检查重名？

在 `create_tag` 函数中添加验证：

```python
if len(name) < 2 or len(name) > 20:
    return jsonify({'success': False, 'message': '标签名称长度需在2-20之间'}), 400

import re
if not re.match(r'^#[0-9A-Fa-f]{6}$', color):
    return jsonify({'success': False, 'message': '颜色格式无效'}), 400
```

### 任务 5.2：在任务列表添加标签筛选

打开 [frontend/src/views/tasks/TaskList.vue](file:///f:/work_zt/trae_project/taskmanager/frontend/src/views/tasks/TaskList.vue)，在筛选栏中添加标签筛选下拉框：

```html
<el-col :xs="12" :sm="4">
  <el-select v-model="filters.tag_id" placeholder="标签" clearable @change="fetchData">
    <el-option
      v-for="tag in tagStore.tags"
      :key="tag.id"
      :label="tag.name"
      :value="tag.id"
    />
  </el-select>
</el-col>
```

然后修改后端 [backend/app/api/v1/tasks.py](file:///f:/work_zt/trae_project/taskmanager/backend/app/api/v1/tasks.py) 的 `get_tasks` 函数，添加标签筛选：

```python
tag_id = request.args.get('tag_id', type=int)
if tag_id:
    from app.models.tag import Tag
    tag = Tag.query.filter_by(id=tag_id, user_id=user_id).first()
    if tag:
        query = query.filter(Task.tags.contains(tag))
```

### 任务 5.3：编写简单的测试

在 `backend/` 下创建 `tests/` 文件夹，新建 `test_tags.py`：

```python
import pytest
from app import create_app, db
from app.models.user import User, Role
from app.models.tag import Tag


@pytest.fixture
def app():
    app = create_app()
    app.config['TESTING'] = True
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///test.db'
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def auth_token(client, app):
    with app.app_context():
        role = Role(name='user', description='普通用户')
        db.session.add(role)
        user = User(username='testuser', email='test@test.com')
        user.set_password('Test1234')
        user.roles.append(role)
        db.session.add(user)
        db.session.commit()

    response = client.post('/api/v1/auth/login', json={
        'username': 'testuser',
        'password': 'Test1234'
    })
    return response.json['data']['access_token']


def test_create_tag(client, auth_token):
    response = client.post('/api/v1/tags',
        json={'name': '工作', 'color': '#409EFF'},
        headers={'Authorization': f'Bearer {auth_token}'}
    )
    assert response.status_code == 201
    assert response.json['success'] is True
    assert response.json['data']['name'] == '工作'


def test_get_tags(client, auth_token):
    client.post('/api/v1/tags',
        json={'name': '学习', 'color': '#67C23A'},
        headers={'Authorization': f'Bearer {auth_token}'}
    )
    response = client.get('/api/v1/tags',
        headers={'Authorization': f'Bearer {auth_token}'}
    )
    assert response.status_code == 200
    assert len(response.json['data']) >= 1


def test_duplicate_tag(client, auth_token):
    client.post('/api/v1/tags',
        json={'name': '生活', 'color': '#E6A23C'},
        headers={'Authorization': f'Bearer {auth_token}'}
    )
    response = client.post('/api/v1/tags',
        json={'name': '生活', 'color': '#F56C6C'},
        headers={'Authorization': f'Bearer {auth_token}'}
    )
    assert response.status_code == 409
```

运行测试：

```bash
cd backend
pip install pytest
python -m pytest tests/test_tags.py -v
```

### 任务 5.4：优化标签创建体验

把阶段四中的 `prompt()` 替换为一个正式的对话框。在 `TaskDetail.vue` 中添加：

```html
<el-dialog v-model="showNewTag" title="新建标签" width="400px">
  <el-form :model="newTagForm" label-position="top">
    <el-form-item label="标签名称">
      <el-input v-model="newTagForm.name" placeholder="如：工作、学习" />
    </el-form-item>
    <el-form-item label="标签颜色">
      <el-color-picker v-model="newTagForm.color" />
    </el-form-item>
  </el-form>
  <template #footer>
    <el-button @click="showNewTag = false">取消</el-button>
    <el-button type="primary" @click="handleCreateTag">创建</el-button>
  </template>
</el-dialog>
```

在 `<script setup>` 中添加：

```javascript
const showNewTag = ref(false)
const newTagForm = reactive({ name: '', color: '#409EFF' })

function handleAddTag(tagId) {
  if (tagId === 'new') {
    showNewTag.value = true
  } else {
    tagStore.addTagToTask(task.value.id, tagId).then(() => refreshTask())
  }
}

async function handleCreateTag() {
  if (!newTagForm.name.trim()) return
  const newTag = await tagStore.createTag(newTagForm)
  await tagStore.addTagToTask(task.value.id, newTag.id)
  showNewTag.value = false
  newTagForm.name = ''
  newTagForm.color = '#409EFF'
  refreshTask()
}
```

### ✅ 阶段五成果验证

- [ ] 标签 API 有完善的参数验证
- [ ] 任务列表支持按标签筛选
- [ ] 测试用例全部通过
- [ ] 新建标签使用正式对话框而非 prompt

---

## 阶段六：部署上线——让全世界看到你的作品

**目标：** 把项目部署到云服务器，让其他人可以访问

**预计时间：** 2-3 天

### 任务 6.1：选择云服务器

推荐选择阿里云或腾讯云的学生优惠服务器（约 9 元/月），配置要求：

- 2 核 CPU
- 4 GB 内存
- 40 GB SSD 系统盘
- CentOS 7 或 Ubuntu 22.04

### 任务 6.2：安装 Docker

SSH 登录服务器后执行：

```bash
curl -fsSL https://get.docker.com | bash
systemctl enable docker
systemctl start docker
docker --version
```

### 任务 6.3：上传项目

在本地 Windows 电脑上，使用 scp 上传项目：

```bash
scp -r f:\work_zt\trae_project\taskmanager\backend root@你的服务器IP:/home/taskmanager/
scp -r f:\work_zt\trae_project\taskmanager\frontend root@你的服务器IP:/home/taskmanager/
scp f:\work_zt\trae_project\taskmanager\docker-compose.yml root@你的服务器IP:/home/taskmanager/
scp f:\work_zt\trae_project\taskmanager\.env.production root@你的服务器IP:/home/taskmanager/
```

### 任务 6.4：配置环境变量

```bash
cd /home/taskmanager
cp .env.production .env
vi .env
```

修改所有密码和密钥（参考 [docs/ops-guide.md](file:///f:/work_zt/trae_project/taskmanager/docs/ops-guide.md) 中的说明）。

### 任务 6.5：启动服务

```bash
docker compose up -d --build
```

等待构建完成后，在浏览器中访问 `http://你的服务器IP/`。

### 任务 6.6：初始化数据库

```bash
docker compose exec backend python -c "
from app import create_app, db
from app.models.user import User, Role
from app.models.tag import Tag
from werkzeug.security import generate_password_hash
app = create_app()
with app.app_context():
    db.create_all()
    if not Role.query.filter_by(name='admin').first():
        db.session.add(Role(name='admin', description='管理员'))
    if not Role.query.filter_by(name='user').first():
        db.session.add(Role(name='user', description='普通用户'))
    db.session.commit()
    print('数据库初始化完成')
"
```

### ✅ 阶段六成果验证

- [ ] 通过公网 IP 可以访问应用
- [ ] 可以注册新用户
- [ ] 可以创建任务和标签
- [ ] 所有功能正常工作

---

## 知识速查手册

### Python 基础

| 概念 | 说明 | 示例 |
|------|------|------|
| 变量 | 存储数据的容器 | `name = "张三"` |
| 字典 | 键值对集合 | `{"name": "张三", "age": 25}` |
| 列表 | 有序集合 | `[1, 2, 3]` |
| 函数 | 可复用的代码块 | `def add(a, b): return a + b` |
| 类 | 对象的模板 | `class User: pass` |
| 装饰器 | 给函数添加功能 | `@jwt_required()` |
| 导入 | 使用其他文件的代码 | `from app import db` |

### Flask 框架核心

| 概念 | 说明 | 示例 |
|------|------|------|
| 路由 | URL 与函数的映射 | `@api_v1.route('/tags')` |
| 请求 | 前端发来的数据 | `request.get_json()` |
| 响应 | 返回给前端的数据 | `jsonify({'success': True})` |
| 蓝图 | 模块化路由 | `api_v1 = Blueprint('api_v1', __name__)` |
| 数据库操作 | 增删改查 | `db.session.add()` / `db.session.commit()` |

### Vue 3 基础

| 概念 | 说明 | 示例 |
|------|------|------|
| 模板 | HTML 结构 | `<template>...</template>` |
| 响应式数据 | 数据变化自动更新视图 | `const count = ref(0)` |
| 计算属性 | 依赖其他数据的派生值 | `const double = computed(() => count.value * 2)` |
| 事件绑定 | 监听用户操作 | `@click="handleClick"` |
| 条件渲染 | 根据条件显示/隐藏 | `v-if="show"` |
| 列表渲染 | 遍历数组 | `v-for="item in list"` |
| 组件 | 可复用的 UI 单元 | `<el-button>` |

### 常见报错与解决

| 报错 | 原因 | 解决方法 |
|------|------|----------|
| `ModuleNotFoundError` | 忘记安装依赖 | `pip install -r requirements.txt` |
| `ImportError` | 导入路径错误 | 检查 from ... import ... 的路径 |
| `401 Unauthorized` | Token 过期或缺失 | 重新登录 |
| `404 Not Found` | URL 路径错误 | 检查路由定义 |
| `500 Internal Server Error` | 后端代码报错 | 查看终端的错误信息 |
| `CORS error` | 跨域请求被拦截 | 检查 Flask-CORS 配置 |
| `npm install 失败` | 网络问题 | 使用 `npm config set registry https://registry.npmmirror.com` |
| 页面空白 | 前端构建错误 | 按 F12 查看 Console 错误 |

---

## 进阶挑战

完成以上 6 个阶段后，你可以尝试以下挑战来进一步提升：

| 挑战 | 难度 | 涉及知识 |
|------|------|----------|
| 给任务添加"评论"功能 | ★★☆ | 数据模型、API、前端组件 |
| 实现任务的"分享"功能（生成分享链接） | ★★★ | Token 机制、权限设计 |
| 添加"任务模板"功能（快速创建相似任务） | ★★☆ | 数据复制、表单预填 |
| 实现拖拽排序节点 | ★★★ | 前端拖拽库、排序算法 |
| 添加邮件通知（任务到期提醒） | ★★★ | 邮件服务、定时任务 |
| 实现 WebSocket 实时通知 | ★★★★ | Socket.IO、长连接 |
| 编写完整的自动化测试套件 | ★★★ | pytest、测试策略 |

---

*这份指南将陪伴你从"打开项目"到"部署上线"的完整旅程。每一步都是你亲手完成，这个项目就是你的作品。加油！*