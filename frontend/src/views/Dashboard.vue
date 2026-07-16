<template>
  <div class="dashboard page-container">
    <h2 class="page-title">仪表盘</h2>

    <!-- 统计卡片 -->
    <el-row :gutter="16" class="stat-cards">
      <el-col :xs="12" :sm="6" v-for="stat in statCards" :key="stat.label">
        <div class="card stat-card" :style="{ borderTop: `3px solid ${stat.color}` }">
          <div class="stat-value" :style="{ color: stat.color }">{{ stat.value }}</div>
          <div class="stat-label">{{ stat.label }}</div>
        </div>
      </el-col>
    </el-row>

    <el-row :gutter="16">
      <!-- 最近任务 -->
      <el-col :xs="24" :lg="16">
        <div class="card">
          <div class="card-header">
            <h3>最近任务</h3>
            <el-button type="primary" size="small" @click="$router.push('/tasks/create')">
              <el-icon><Plus /></el-icon> 新建任务
            </el-button>
          </div>
          <el-table :data="recentTasks" stripe style="width: 100%" v-loading="loading">
            <el-table-column prop="name" label="任务名称" min-width="180">
              <template #default="{ row }">
                <router-link :to="`/tasks/${row.id}`" class="task-link">{{ row.name }}</router-link>
              </template>
            </el-table-column>
            <el-table-column label="进度" width="150">
              <template #default="{ row }">
                <div class="progress-bar">
                  <div class="progress-fill" :style="{ width: row.progress + '%' }" :class="{ low: row.progress < 30 }"></div>
                </div>
                <span class="progress-text">{{ row.progress }}%</span>
              </template>
            </el-table-column>
            <el-table-column label="优先级" width="90">
              <template #default="{ row }">
                <el-tag :type="priorityType(row.priority)" size="small">{{ priorityLabel(row.priority) }}</el-tag>
              </template>
            </el-table-column>
            <el-table-column label="截止日期" width="110" class-name="hide-on-mobile">
              <template #default="{ row }">
                <span :class="{ 'overdue': isOverdue(row) }">{{ formatDate(row.end_date) }}</span>
              </template>
            </el-table-column>
          </el-table>
        </div>
      </el-col>

      <!-- 快捷操作 -->
      <el-col :xs="24" :lg="8">
        <div class="card">
          <div class="card-header">
            <h3>快捷操作</h3>
          </div>
          <div class="quick-actions">
            <el-button class="action-btn btn-primary" @click="$router.push('/tasks/create')">
              <el-icon><Plus /></el-icon> 创建新任务
            </el-button>
            <el-button class="action-btn btn-secondary" @click="$router.push('/tasks')">
              <el-icon><List /></el-icon> 查看所有任务
            </el-button>
            <el-button class="action-btn btn-tertiary" @click="$router.push('/stats')">
              <el-icon><TrendCharts /></el-icon> 数据统计
            </el-button>
          </div>
        </div>

        <div class="card">
          <div class="card-header">
            <h3>逾期任务</h3>
          </div>
          <div v-if="overdueTasks.length === 0" class="empty-text">暂无逾期任务</div>
          <div v-else>
            <div v-for="task in overdueTasks" :key="task.id" class="overdue-item">
              <router-link :to="`/tasks/${task.id}`">{{ task.name }}</router-link>
              <span class="overdue-date">截止: {{ formatDate(task.end_date) }}</span>
            </div>
          </div>
        </div>
      </el-col>
    </el-row>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useTaskStore } from '@/stores/tasks'
import api from '@/utils/api'
import dayjs from 'dayjs'

const taskStore = useTaskStore()
const loading = ref(false)
const overview = ref({})
const recentTasks = ref([])

const statCards = computed(() => [
  { label: '总任务数', value: overview.value.total_tasks || 0, color: '#409eff' },
  { label: '进行中', value: overview.value.in_progress_tasks || 0, color: '#e6a23c' },
  { label: '已完成', value: overview.value.completed_tasks || 0, color: '#67c23a' },
  { label: '已逾期', value: overview.value.overdue_tasks || 0, color: '#f56c6c' }
])

const overdueTasks = computed(() =>
  recentTasks.value.filter(t => isOverdue(t))
)

function priorityType(p) {
  const map = { urgent: 'danger', high: 'warning', medium: '', low: 'info' }
  return map[p] || ''
}

function priorityLabel(p) {
  const map = { urgent: '紧急', high: '高', medium: '中', low: '低' }
  return map[p] || p
}

function formatDate(d) {
  return d ? dayjs(d).format('MM-DD') : '-'
}

function isOverdue(task) {
  return task.end_date && dayjs(task.end_date).isBefore(dayjs()) && task.status !== 'completed'
}

onMounted(async () => {
  loading.value = true
  try {
    const [statsData, tasksData] = await Promise.all([
      api.get('/stats/overview'),
      api.get('/tasks', { params: { per_page: 10 } })
    ])
    overview.value = statsData.data
    recentTasks.value = tasksData.data.tasks
  } finally {
    loading.value = false
  }
})
</script>

<style lang="scss" scoped>
.page-title {
  font-size: 22px;
  margin-bottom: 20px;
  color: #303133;
}

.stat-cards {
  margin-bottom: 20px;
}

.stat-card {
  text-align: center;
  padding: 20px 16px;

  .stat-value {
    font-size: 32px;
    font-weight: 700;
    margin-bottom: 4px;
  }

  .stat-label {
    font-size: 14px;
    color: #909399;
  }
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16px;

  h3 {
    font-size: 16px;
    color: #303133;
  }
}

.task-link {
  color: #409eff;
  text-decoration: none;
  &:hover { text-decoration: underline; }
}

.progress-text {
  font-size: 12px;
  color: #909399;
  margin-left: 8px;
}

.overdue { color: #f56c6c; }

.quick-actions {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.action-btn {
  width: 100%;
  height: 44px;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  border-radius: 8px;
  font-size: 14px;
  font-weight: 500;
  transition: all 0.2s ease;
  border: none;

  &:hover {
    transform: translateY(-1px);
    box-shadow: 0 4px 12px rgba(0, 0, 0, 0.1);
  }

  &:active {
    transform: translateY(0);
  }

  .el-icon {
    font-size: 16px;
  }
}

.btn-primary {
  background: linear-gradient(135deg, #409eff 0%, #67c23a 100%);
  color: #fff;

  &:hover {
    background: linear-gradient(135deg, #66b1ff 0%, #85ce61 100%);
    color: #fff;
  }
}

.btn-secondary {
  background: linear-gradient(135deg, #606266 0%, #909399 100%);
  color: #fff;

  &:hover {
    background: linear-gradient(135deg, #7a7c80 0%, #a6a9ad 100%);
    color: #fff;
  }
}

.btn-tertiary {
  background: linear-gradient(135deg, #e6a23c 0%, #f56c6c 100%);
  color: #fff;

  &:hover {
    background: linear-gradient(135deg, #f0b85a 0%, #f78989 100%);
    color: #fff;
  }
}

.empty-text {
  color: #c0c4cc;
  text-align: center;
  padding: 20px 0;
}

.overdue-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 8px 0;
  border-bottom: 1px solid #f0f0f0;

  a {
    color: #f56c6c;
    text-decoration: none;
    &:hover { text-decoration: underline; }
  }

  .overdue-date {
    font-size: 12px;
    color: #f56c6c;
  }
}
</style>
