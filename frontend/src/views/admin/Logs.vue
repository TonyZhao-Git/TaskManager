<template>
  <div class="admin-logs-page page-container">
    <div class="page-header">
      <h2 class="page-title">操作日志</h2>
      <el-button type="primary" @click="fetchLogs">刷新</el-button>
    </div>

    <el-card>
      <el-form :inline="true" :model="filterForm" class="filter-form">
        <el-form-item label="用户ID">
          <el-input v-model.number="filterForm.user_id" placeholder="用户ID" clearable />
        </el-form-item>
        <el-form-item label="模块">
          <el-select v-model="filterForm.module" placeholder="请选择" clearable>
            <el-option label="任务" value="tasks" />
            <el-option label="节点" value="nodes" />
            <el-option label="附件" value="attachments" />
            <el-option label="用户" value="users" />
          </el-select>
        </el-form-item>
        <el-form-item label="操作">
          <el-select v-model="filterForm.action" placeholder="请选择" clearable>
            <el-option label="创建" value="create" />
            <el-option label="更新" value="update" />
            <el-option label="删除" value="delete" />
            <el-option label="查询" value="query" />
          </el-select>
        </el-form-item>
        <el-form-item label="开始时间">
          <el-date-picker v-model="filterForm.start_date" type="datetime" placeholder="选择时间" format="YYYY-MM-DD HH:mm" />
        </el-form-item>
        <el-form-item label="结束时间">
          <el-date-picker v-model="filterForm.end_date" type="datetime" placeholder="选择时间" format="YYYY-MM-DD HH:mm" />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="fetchLogs">搜索</el-button>
          <el-button @click="resetFilter">重置</el-button>
        </el-form-item>
      </el-form>

      <el-table :data="logs" stripe v-loading="loading" @row-click="showDetail" style="cursor: pointer">
        <el-table-column prop="id" label="ID" width="60" />
        <el-table-column prop="username" label="用户" width="100" />
        <el-table-column label="操作" width="80">
          <template #default="{ row }">
            <el-tag :type="getActionType(row.action)" size="small">{{ getActionLabel(row.action) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="模块" width="80">
          <template #default="{ row }">
            <el-tag size="small">{{ getModuleLabel(row.module) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="target_name" label="目标" width="150" show-overflow-tooltip />
        <el-table-column prop="ip_address" label="IP地址" width="130" />
        <el-table-column label="状态" width="80">
          <template #default="{ row }">
            <el-tag :type="row.success ? 'success' : 'danger'" size="small">
              {{ row.success ? '成功' : '失败' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="created_at" label="时间" :formatter="formatTime" width="160" />
      </el-table>

      <el-pagination
        v-model:current-page="pagination.page"
        v-model:page-size="pagination.per_page"
        :total="pagination.total"
        :page-sizes="[10, 20, 50, 100]"
        layout="total, sizes, prev, pager, next, jumper"
        @size-change="fetchLogs"
        @current-change="fetchLogs"
        style="margin-top: 20px"
      />
    </el-card>

    <el-dialog v-model="detailVisible" title="日志详情" width="700px">
      <el-descriptions :column="1" border v-if="currentLog">
        <el-descriptions-item label="ID">{{ currentLog.id }}</el-descriptions-item>
        <el-descriptions-item label="用户">{{ currentLog.username }} (ID: {{ currentLog.user_id }})</el-descriptions-item>
        <el-descriptions-item label="操作">{{ getActionLabel(currentLog.action) }}</el-descriptions-item>
        <el-descriptions-item label="模块">{{ getModuleLabel(currentLog.module) }}</el-descriptions-item>
        <el-descriptions-item label="目标ID">{{ currentLog.target_id || '-' }}</el-descriptions-item>
        <el-descriptions-item label="目标名称">{{ currentLog.target_name || '-' }}</el-descriptions-item>
        <el-descriptions-item label="IP地址">{{ currentLog.ip_address || '-' }}</el-descriptions-item>
        <el-descriptions-item label="User-Agent">{{ currentLog.user_agent || '-' }}</el-descriptions-item>
        <el-descriptions-item label="状态">
          <el-tag :type="currentLog.success ? 'success' : 'danger'">
            {{ currentLog.success ? '成功' : '失败' }}
          </el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="错误信息" v-if="!currentLog.success">
          <el-text type="danger">{{ currentLog.error_message }}</el-text>
        </el-descriptions-item>
        <el-descriptions-item label="请求数据">
          <pre class="json-data">{{ formatJson(currentLog.request_data) }}</pre>
        </el-descriptions-item>
        <el-descriptions-item label="响应数据">
          <pre class="json-data">{{ formatJson(currentLog.response_data) }}</pre>
        </el-descriptions-item>
        <el-descriptions-item label="操作时间">{{ formatTime(currentLog) }}</el-descriptions-item>
      </el-descriptions>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import api from '@/utils/api'
import dayjs from 'dayjs'

const loading = ref(false)
const detailVisible = ref(false)
const currentLog = ref(null)
const logs = ref([])

const filterForm = reactive({
  user_id: null,
  module: '',
  action: '',
  start_date: null,
  end_date: null
})

const pagination = reactive({
  page: 1,
  per_page: 20,
  total: 0
})

function formatTime(row) {
  return dayjs(row.created_at).format('YYYY-MM-DD HH:mm:ss')
}

function formatJson(data) {
  if (!data) return '-'
  try {
    return JSON.stringify(JSON.parse(data), null, 2)
  } catch {
    return data
  }
}

function getActionType(action) {
  const types = {
    create: 'success',
    update: 'warning',
    delete: 'danger',
    query: 'info'
  }
  return types[action] || 'info'
}

function getActionLabel(action) {
  const labels = {
    create: '创建',
    update: '更新',
    delete: '删除',
    query: '查询'
  }
  return labels[action] || action
}

function getModuleLabel(module) {
  const labels = {
    tasks: '任务',
    nodes: '节点',
    attachments: '附件',
    users: '用户'
  }
  return labels[module] || module
}

async function fetchLogs() {
  loading.value = true
  try {
    const params = {
      page: pagination.page,
      per_page: pagination.per_page
    }
    
    if (filterForm.user_id) params.user_id = filterForm.user_id
    if (filterForm.module) params.module = filterForm.module
    if (filterForm.action) params.action = filterForm.action
    if (filterForm.start_date) params.start_date = dayjs(filterForm.start_date).format('YYYY-MM-DDTHH:mm:ss')
    if (filterForm.end_date) params.end_date = dayjs(filterForm.end_date).format('YYYY-MM-DDTHH:mm:ss')

    const data = await api.get('/admin/logs', { params })
    logs.value = data.data.logs
    pagination.total = data.data.total
  } catch (err) {
    ElMessage.error(err.message || '获取日志失败')
  } finally {
    loading.value = false
  }
}

function resetFilter() {
  Object.assign(filterForm, {
    user_id: null,
    module: '',
    action: '',
    start_date: null,
    end_date: null
  })
  fetchLogs()
}

function showDetail(row) {
  currentLog.value = row
  detailVisible.value = true
}

onMounted(() => {
  fetchLogs()
})
</script>

<style lang="scss" scoped>
.page-title {
  font-size: 22px;
  margin-bottom: 0;
  color: #303133;
}

.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
}

.filter-form {
  margin-bottom: 16px;
}

.json-data {
  margin: 0;
  padding: 12px;
  background: #f5f7fa;
  border-radius: 4px;
  font-size: 12px;
  max-height: 300px;
  overflow: auto;
}
</style>