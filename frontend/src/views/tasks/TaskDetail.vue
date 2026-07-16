<template>
  <div class="task-detail page-container" v-loading="loading">
    <div class="page-header" v-if="task">
      <div class="header-left">
        <el-button text @click="$router.back()">
          <el-icon><ArrowLeft /></el-icon> 返回
        </el-button>
        <h2>{{ task.name }}</h2>
      </div>
      <div class="header-actions">
        <el-button @click="$router.push(`/tasks/${task.id}/edit`)">编辑</el-button>
        <el-button type="primary" @click="showAddNode = true">
          <el-icon><Plus /></el-icon> 添加节点
        </el-button>
      </div>
    </div>

    <!-- 任务信息 -->
    <div class="card" v-if="task">
      <el-descriptions :column="isMobile ? 1 : 3" border>
        <el-descriptions-item label="状态">
          <el-tag :type="statusType(task.status)">{{ statusLabel(task.status) }}</el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="优先级">
          <el-tag :type="priorityType(task.priority)">{{ priorityLabel(task.priority) }}</el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="进度">
          <div class="progress-section">
            <div class="progress-bar" style="flex: 1">
              <div class="progress-fill" :style="{ width: task.progress + '%' }" :class="{ low: task.progress < 30 }"></div>
            </div>
            <span style="margin-left: 8px; font-weight: 500">{{ task.progress }}%</span>
          </div>
        </el-descriptions-item>
        <el-descriptions-item label="开始日期">{{ formatDate(task.start_date) }}</el-descriptions-item>
        <el-descriptions-item label="截止日期">
          <span :class="{ overdue: isOverdue }">{{ formatDate(task.end_date) }}</span>
        </el-descriptions-item>
        <el-descriptions-item label="创建时间">{{ formatDate(task.created_at) }}</el-descriptions-item>
      </el-descriptions>
      <div v-if="task.description" class="task-description">
        <h4>任务描述</h4>
        <p>{{ task.description }}</p>
      </div>
    </div>

    <!-- 时间轴节点 -->
    <div class="card" v-if="task">
      <h3 class="section-title">任务节点</h3>
      <div v-if="task.nodes && task.nodes.length > 0" class="timeline-container">
        <NodeItem
          v-for="node in task.nodes"
          :key="node.id"
          :node="node"
          :task-id="task.id"
          @refresh="refreshTask"
          @add-child="handleAddChild"
        />
      </div>
      <el-empty v-else description="暂无节点，点击上方按钮添加" />
    </div>

    <!-- 添加节点对话框 -->
    <el-dialog v-model="showAddNode" :title="parentNode ? '添加子节点' : '添加节点'" width="500px">
      <el-form ref="nodeFormRef" :model="nodeForm" :rules="nodeRules" label-position="top">
        <el-form-item label="节点名称" prop="name">
          <el-input v-model="nodeForm.name" placeholder="请输入节点名称" />
        </el-form-item>
        <el-form-item label="计划日期">
          <el-date-picker v-model="nodeForm.planned_date" type="datetime" placeholder="选择计划日期" style="width: 100%" value-format="YYYY-MM-DDTHH:mm:ss" />
        </el-form-item>
        <el-form-item label="工时（小时）">
          <el-input-number v-model="nodeForm.work_hours" :min="0" :step="0.5" style="width: 100%" />
        </el-form-item>
        <el-form-item label="描述">
          <el-input v-model="nodeForm.description" type="textarea" :rows="3" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showAddNode = false">取消</el-button>
        <el-button type="primary" :loading="savingNode" @click="handleAddNode">确定</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { useTaskStore } from '@/stores/tasks'
import { ElMessage } from 'element-plus'
import dayjs from 'dayjs'
import NodeItem from '@/components/NodeItem.vue'

const route = useRoute()
const taskStore = useTaskStore()
const loading = ref(false)
const task = ref(null)
const showAddNode = ref(false)
const savingNode = ref(false)
const parentNode = ref(null)
const nodeFormRef = ref()

const isMobile = computed(() => window.innerWidth < 768)
const isOverdue = computed(() =>
  task.value?.end_date && dayjs(task.value.end_date).isBefore(dayjs()) && task.value.status !== 'completed'
)

const nodeForm = reactive({
  name: '',
  description: '',
  planned_date: '',
  work_hours: 0,
  parent_id: null
})

const nodeRules = {
  name: [{ required: true, message: '请输入节点名称', trigger: 'blur' }]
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
  return d ? dayjs(d).format('YYYY-MM-DD HH:mm') : '-'
}

async function refreshTask() {
  task.value = await taskStore.fetchTask(route.params.id)
}

function handleAddChild(node) {
  parentNode.value = node
  nodeForm.parent_id = node.id
  nodeForm.name = ''
  nodeForm.description = ''
  nodeForm.planned_date = ''
  nodeForm.work_hours = 0
  showAddNode.value = true
}

async function handleAddNode() {
  const valid = await nodeFormRef.value.validate().catch(() => false)
  if (!valid) return

  savingNode.value = true
  try {
    await taskStore.createNode(route.params.id, { ...nodeForm })
    ElMessage.success('节点添加成功')
    showAddNode.value = false
    parentNode.value = null
    nodeForm.parent_id = null
    nodeForm.name = ''
    nodeForm.description = ''
    nodeForm.planned_date = ''
    nodeForm.work_hours = 0
    await refreshTask()
  } catch (err) {
    ElMessage.error(err.message || '添加失败')
  } finally {
    savingNode.value = false
  }
}

onMounted(async () => {
  loading.value = true
  try {
    await refreshTask()
  } finally {
    loading.value = false
  }
})
</script>

<style lang="scss" scoped>
.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
  flex-wrap: wrap;
  gap: 12px;

  .header-left {
    display: flex;
    align-items: center;
    gap: 8px;

    h2 {
      font-size: 20px;
      color: #303133;
    }
  }
}

.section-title {
  font-size: 16px;
  color: #303133;
  margin-bottom: 16px;
}

.task-description {
  margin-top: 16px;
  padding-top: 16px;
  border-top: 1px solid #ebeef5;

  h4 {
    margin-bottom: 8px;
    color: #606266;
  }

  p {
    color: #303133;
    line-height: 1.6;
  }
}

.overdue {
  color: #f56c6c;
  font-weight: 500;
}
</style>
