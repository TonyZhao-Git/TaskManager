<template>
  <div class="task-list page-container">
    <div class="page-header">
      <h2>任务列表</h2>
      <el-button type="primary" @click="$router.push('/tasks/create')">
        <el-icon><Plus /></el-icon> 新建任务
      </el-button>
    </div>

    <!-- 筛选栏 -->
    <div class="card filter-bar">
      <el-row :gutter="12" align="middle">
        <el-col :xs="24" :sm="6">
          <el-input v-model="filters.search" placeholder="搜索任务名称" prefix-icon="Search" clearable @input="handleSearch" />
        </el-col>
        <el-col :xs="12" :sm="4">
          <el-select v-model="filters.status" placeholder="状态" clearable @change="fetchData">
            <el-option label="待开始" value="pending" />
            <el-option label="进行中" value="in_progress" />
            <el-option label="已完成" value="completed" />
            <el-option label="已归档" value="archived" />
          </el-select>
        </el-col>
        <el-col :xs="12" :sm="4">
          <el-select v-model="filters.priority" placeholder="优先级" clearable @change="fetchData">
            <el-option label="紧急" value="urgent" />
            <el-option label="高" value="high" />
            <el-option label="中" value="medium" />
            <el-option label="低" value="low" />
          </el-select>
        </el-col>
        <el-col :xs="12" :sm="4">
          <el-select v-model="filters.sort_by" placeholder="排序" @change="fetchData">
            <el-option label="创建时间" value="created_at" />
            <el-option label="截止日期" value="end_date" />
            <el-option label="优先级" value="priority" />
            <el-option label="进度" value="progress" />
          </el-select>
        </el-col>
        <el-col :xs="12" :sm="4">
          <el-checkbox v-model="filters.archived" true-value="true" false-value="false" @change="fetchData">显示归档</el-checkbox>
        </el-col>
      </el-row>
    </div>

    <!-- 任务卡片列表（移动端友好） -->
    <div class="task-cards" v-loading="taskStore.loading">
      <div v-for="task in taskStore.tasks" :key="task.id" class="card task-card" @click="$router.push(`/tasks/${task.id}`)">
        <div class="task-card-header">
          <h3 class="task-name">{{ task.name }}</h3>
          <el-dropdown trigger="click" @command="(cmd) => handleAction(cmd, task)" @click.stop>
            <el-button text size="small" :icon="'MoreFilled'" @click.stop />
            <template #dropdown>
              <el-dropdown-menu>
                <el-dropdown-item command="edit">编辑</el-dropdown-item>
                <el-dropdown-item command="archive">{{ task.status === 'archived' ? '取消归档' : '归档' }}</el-dropdown-item>
                <el-dropdown-item command="delete" style="color: #f56c6c">删除</el-dropdown-item>
              </el-dropdown-menu>
            </template>
          </el-dropdown>
        </div>
        <p v-if="task.description" class="task-desc">{{ task.description }}</p>
        <div class="task-card-body">
          <div class="progress-section">
            <div class="progress-bar">
              <div class="progress-fill" :style="{ width: task.progress + '%' }" :class="{ low: task.progress < 30 }"></div>
            </div>
            <span class="progress-text">{{ task.progress }}%</span>
          </div>
          <div class="task-meta">
            <el-tag :type="statusType(task.status)" size="small">{{ statusLabel(task.status) }}</el-tag>
            <el-tag :type="priorityType(task.priority)" size="small">{{ priorityLabel(task.priority) }}</el-tag>
            <span v-if="task.end_date" class="task-date" :class="{ overdue: isOverdue(task) }">
              <el-icon><Clock /></el-icon> {{ formatDate(task.end_date) }}
            </span>
          </div>
        </div>
      </div>

      <el-empty v-if="!taskStore.loading && taskStore.tasks.length === 0" description="暂无任务" />
    </div>

    <!-- 分页 -->
    <div class="pagination" v-if="taskStore.pagination.pages > 1">
      <el-pagination
        v-model:current-page="taskStore.pagination.page"
        :page-size="taskStore.pagination.per_page"
        :total="taskStore.pagination.total"
        layout="prev, pager, next"
        @current-change="fetchData"
      />
    </div>
  </div>
</template>

<script setup>
import { reactive, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { useTaskStore } from '@/stores/tasks'
import { ElMessage, ElMessageBox } from 'element-plus'
import dayjs from 'dayjs'

const router = useRouter()
const taskStore = useTaskStore()

const filters = reactive({
  search: '',
  status: '',
  priority: '',
  sort_by: 'created_at',
  archived: 'false'
})

let searchTimer = null
function handleSearch() {
  clearTimeout(searchTimer)
  searchTimer = setTimeout(fetchData, 300)
}

function fetchData() {
  const params = { ...filters, page: taskStore.pagination.page }
  Object.keys(params).forEach(k => {
    if (!params[k]) delete params[k]
  })
  taskStore.fetchTasks(params)
}

function statusType(s) {
  const map = { pending: 'info', in_progress: 'warning', completed: 'success', archived: '' }
  return map[s] || ''
}

function statusLabel(s) {
  const map = { pending: '待开始', in_progress: '进行中', completed: '已完成', archived: '已归档' }
  return map[s] || s
}

function priorityType(p) {
  const map = { urgent: 'danger', high: 'warning', medium: '', low: 'info' }
  return map[p] || ''
}

function priorityLabel(p) {
  const map = { urgent: '紧急', high: '高', medium: '中', low: '低' }
  return map[p] || p
}

function formatDate(d) {
  return d ? dayjs(d).format('YYYY-MM-DD') : '-'
}

function isOverdue(task) {
  return task.end_date && dayjs(task.end_date).isBefore(dayjs()) && task.status !== 'completed'
}

async function handleAction(command, task) {
  if (command === 'edit') {
    router.push(`/tasks/${task.id}/edit`)
  } else if (command === 'archive') {
    await taskStore.archiveTask(task.id)
    ElMessage.success('操作成功')
    fetchData()
  } else if (command === 'delete') {
    await ElMessageBox.confirm('确定删除此任务？此操作不可撤销', '确认删除', { type: 'warning' })
    await taskStore.deleteTask(task.id)
    ElMessage.success('删除成功')
    fetchData()
  }
}

onMounted(fetchData)
</script>

<style lang="scss" scoped>
.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;

  h2 {
    font-size: 22px;
    color: #303133;
  }
}

.filter-bar {
  margin-bottom: 16px;

  .el-select {
    width: 100%;
  }
}

.task-card {
  cursor: pointer;
  transition: box-shadow 0.2s;

  &:hover {
    box-shadow: 0 4px 16px rgba(0, 0, 0, 0.1);
  }
}

.task-card-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;

  .task-name {
    font-size: 16px;
    color: #303133;
    flex: 1;
    margin-right: 8px;
  }
}

.task-desc {
  color: #909399;
  font-size: 13px;
  margin: 8px 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.task-card-body {
  margin-top: 12px;
}

.progress-section {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 10px;

  .progress-bar {
    flex: 1;
  }

  .progress-text {
    font-size: 13px;
    color: #606266;
    font-weight: 500;
    min-width: 40px;
  }
}

.task-meta {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;

  .task-date {
    font-size: 12px;
    color: #909399;
    display: flex;
    align-items: center;
    gap: 4px;

    &.overdue {
      color: #f56c6c;
    }
  }
}

.pagination {
  display: flex;
  justify-content: center;
  margin-top: 20px;
}
</style>
