<template>
  <div class="admin-page page-container">
    <h2 class="page-title">系统管理</h2>
    
    <el-row :gutter="20">
      <el-col :xs="24" :sm="12" :md="6">
        <el-card shadow="hover" class="stat-card" @click="router.push('/admin/users')">
          <div class="stat-content">
            <el-icon class="stat-icon user-icon"><User /></el-icon>
            <div class="stat-info">
              <div class="stat-value">{{ stats.totalUsers }}</div>
              <div class="stat-label">总用户数</div>
            </div>
          </div>
        </el-card>
      </el-col>
      <el-col :xs="24" :sm="12" :md="6">
        <el-card shadow="hover" class="stat-card" @click="router.push('/admin/logs')">
          <div class="stat-content">
            <el-icon class="stat-icon log-icon"><Document /></el-icon>
            <div class="stat-info">
              <div class="stat-value">{{ stats.totalLogs }}</div>
              <div class="stat-label">操作日志</div>
            </div>
          </div>
        </el-card>
      </el-col>
      <el-col :xs="24" :sm="12" :md="6">
        <el-card shadow="hover" class="stat-card">
          <div class="stat-content">
            <el-icon class="stat-icon success-icon"><CircleCheck /></el-icon>
            <div class="stat-info">
              <div class="stat-value">{{ stats.successLogs }}</div>
              <div class="stat-label">成功操作</div>
            </div>
          </div>
        </el-card>
      </el-col>
      <el-col :xs="24" :sm="12" :md="6">
        <el-card shadow="hover" class="stat-card">
          <div class="stat-content">
            <el-icon class="stat-icon error-icon"><CircleClose /></el-icon>
            <div class="stat-info">
              <div class="stat-value">{{ stats.failedLogs }}</div>
              <div class="stat-label">失败操作</div>
            </div>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <el-row :gutter="20" style="margin-top: 20px">
      <el-col :xs="24" :md="12">
        <el-card>
          <template #header>
            <div class="card-header">
              <span>快速操作</span>
            </div>
          </template>
          <div class="quick-actions">
            <el-button type="primary" @click="router.push('/admin/users')">用户管理</el-button>
            <el-button type="success" @click="router.push('/admin/logs')">操作日志</el-button>
            <el-button type="warning" @click="handleCreateUser">创建用户</el-button>
          </div>
        </el-card>
      </el-col>
      <el-col :xs="24" :md="12">
        <el-card>
          <template #header>
            <div class="card-header">
              <span>最近操作</span>
            </div>
          </template>
          <el-table :data="recentLogs" stripe style="width: 100%">
            <el-table-column prop="username" label="用户" width="80" />
            <el-table-column prop="action" label="操作" width="80" />
            <el-table-column prop="module" label="模块" width="80" />
            <el-table-column prop="created_at" label="时间" :formatter="formatTime" />
          </el-table>
        </el-card>
      </el-col>
    </el-row>

    <el-dialog v-model="dialogVisible" title="创建用户" width="500px">
      <el-form ref="formRef" :model="form" :rules="rules" label-width="80px">
        <el-form-item label="用户名" prop="username">
          <el-input v-model="form.username" placeholder="请输入用户名" />
        </el-form-item>
        <el-form-item label="邮箱" prop="email">
          <el-input v-model="form.email" placeholder="请输入邮箱" />
        </el-form-item>
        <el-form-item label="密码" prop="password">
          <el-input v-model="form.password" type="password" placeholder="请输入密码" />
        </el-form-item>
        <el-form-item label="角色" prop="role">
          <el-select v-model="form.role" placeholder="请选择角色">
            <el-option label="普通用户" value="user" />
            <el-option label="管理员" value="admin" />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="submitting" @click="handleSubmit">确定</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import api from '@/utils/api'
import dayjs from 'dayjs'

const router = useRouter()
const formRef = ref()
const dialogVisible = ref(false)
const submitting = ref(false)

const stats = ref({
  totalUsers: 0,
  totalLogs: 0,
  successLogs: 0,
  failedLogs: 0
})

const recentLogs = ref([])

const form = reactive({
  username: '',
  email: '',
  password: '',
  role: 'user'
})

const rules = {
  username: [{ required: true, message: '请输入用户名', trigger: 'blur' }],
  email: [
    { required: true, message: '请输入邮箱', trigger: 'blur' },
    { type: 'email', message: '请输入有效的邮箱地址', trigger: 'blur' }
  ],
  password: [
    { required: true, message: '请输入密码', trigger: 'blur' },
    { min: 8, message: '密码至少8位', trigger: 'blur' }
  ],
  role: [{ required: true, message: '请选择角色', trigger: 'change' }]
}

function formatTime(row) {
  return dayjs(row.created_at).format('MM-DD HH:mm')
}

async function fetchStats() {
  try {
    const data = await api.get('/admin/logs/stats')
    stats.value = data.data
  } catch (err) {
    console.error('获取统计信息失败:', err)
  }
}

async function fetchRecentLogs() {
  try {
    const data = await api.get('/admin/logs', { params: { per_page: 5 } })
    recentLogs.value = data.data.logs
  } catch (err) {
    console.error('获取日志失败:', err)
  }
}

function handleCreateUser() {
  dialogVisible.value = true
}

async function handleSubmit() {
  const valid = await formRef.value.validate().catch(() => false)
  if (!valid) return

  submitting.value = true
  try {
    await api.post('/admin/users', form)
    ElMessage.success('用户创建成功')
    dialogVisible.value = false
    fetchStats()
    Object.assign(form, { username: '', email: '', password: '', role: 'user' })
  } catch (err) {
    ElMessage.error(err.message || '创建失败')
  } finally {
    submitting.value = false
  }
}

onMounted(() => {
  fetchStats()
  fetchRecentLogs()
})
</script>

<style lang="scss" scoped>
.page-title {
  font-size: 22px;
  margin-bottom: 20px;
  color: #303133;
}

.stat-card {
  cursor: pointer;
  transition: transform 0.2s;

  &:hover {
    transform: translateY(-4px);
  }
}

.stat-content {
  display: flex;
  align-items: center;
  gap: 16px;
}

.stat-icon {
  font-size: 40px;

  &.user-icon { color: #409eff; }
  &.log-icon { color: #67c23a; }
  &.success-icon { color: #67c23a; }
  &.error-icon { color: #f56c6c; }
}

.stat-info {
  flex: 1;
}

.stat-value {
  font-size: 28px;
  font-weight: 600;
  color: #303133;
  line-height: 1;
}

.stat-label {
  font-size: 14px;
  color: #909399;
  margin-top: 8px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.quick-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
}
</style>