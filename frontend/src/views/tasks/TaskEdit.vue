<template>
  <div class="task-edit page-container">
    <h2 class="page-title">编辑任务</h2>
    <div class="card" v-loading="loading">
      <el-form ref="formRef" :model="form" :rules="rules" label-position="top" v-if="form.name !== undefined">
        <el-row :gutter="20">
          <el-col :xs="24" :sm="16">
            <el-form-item label="任务名称" prop="name">
              <el-input v-model="form.name" maxlength="200" show-word-limit />
            </el-form-item>
          </el-col>
          <el-col :xs="24" :sm="8">
            <el-form-item label="优先级" prop="priority">
              <el-select v-model="form.priority" style="width: 100%">
                <el-option label="低" value="low" />
                <el-option label="中" value="medium" />
                <el-option label="高" value="high" />
                <el-option label="紧急" value="urgent" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
        <el-form-item label="状态">
          <el-select v-model="form.status" style="width: 100%">
            <el-option label="待开始" value="pending" />
            <el-option label="进行中" value="in_progress" />
            <el-option label="已完成" value="completed" />
            <el-option label="已归档" value="archived" />
          </el-select>
        </el-form-item>
        <el-form-item label="任务描述">
          <el-input v-model="form.description" type="textarea" :rows="4" />
        </el-form-item>
        <el-row :gutter="20">
          <el-col :xs="12" :sm="8">
            <el-form-item label="开始日期">
              <el-date-picker v-model="form.start_date" type="datetime" style="width: 100%" value-format="YYYY-MM-DDTHH:mm:ss" />
            </el-form-item>
          </el-col>
          <el-col :xs="12" :sm="8">
            <el-form-item label="截止日期">
              <el-date-picker v-model="form.end_date" type="datetime" style="width: 100%" value-format="YYYY-MM-DDTHH:mm:ss" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-form-item>
          <el-button type="primary" :loading="saving" @click="handleSubmit">保存修改</el-button>
          <el-button @click="$router.back()">取消</el-button>
        </el-form-item>
      </el-form>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useTaskStore } from '@/stores/tasks'
import { ElMessage } from 'element-plus'

const route = useRoute()
const router = useRouter()
const taskStore = useTaskStore()
const formRef = ref()
const loading = ref(false)
const saving = ref(false)

const form = reactive({
  name: undefined,
  description: '',
  priority: 'medium',
  status: 'pending',
  start_date: '',
  end_date: ''
})

const rules = {
  name: [{ required: true, message: '请输入任务名称', trigger: 'blur' }],
  priority: [{ required: true, message: '请选择优先级', trigger: 'change' }]
}

async function handleSubmit() {
  const valid = await formRef.value.validate().catch(() => false)
  if (!valid) return

  saving.value = true
  try {
    await taskStore.updateTask(route.params.id, { ...form })
    ElMessage.success('修改成功')
    router.push(`/tasks/${route.params.id}`)
  } catch (err) {
    ElMessage.error(err.message || '修改失败')
  } finally {
    saving.value = false
  }
}

onMounted(async () => {
  loading.value = true
  try {
    const task = await taskStore.fetchTask(route.params.id)
    form.name = task.name
    form.description = task.description
    form.priority = task.priority
    form.status = task.status
    form.start_date = task.start_date
    form.end_date = task.end_date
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
</style>
