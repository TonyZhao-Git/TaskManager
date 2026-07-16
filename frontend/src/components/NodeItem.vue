<template>
  <div class="node-item" :class="{ completed: node.completed }">
    <div class="timeline-node">
      <div class="node-header">
        <div class="node-left">
          <el-checkbox
            v-model="localCompleted"
            @change="handleToggleComplete"
          />
          <span class="node-name" :class="{ 'line-through': node.completed }">{{ node.name }}</span>
          <el-tag v-if="node.planned_date" size="small" type="info" style="margin-left: 8px">
            {{ formatDate(node.planned_date) }}
          </el-tag>
          <el-tag v-if="node.work_hours > 0" size="small" style="margin-left: 4px">
            {{ node.work_hours }}h
          </el-tag>
        </div>
        <div class="node-actions">
          <el-button text size="small" @click="showEditNode = true">编辑</el-button>
          <el-button text size="small" @click="$emit('addChild', node)">添加子节点</el-button>
          <el-button text size="small" type="danger" @click="handleDelete">删除</el-button>
        </div>
      </div>

      <!-- 节点描述 -->
      <p v-if="node.description" class="node-desc">{{ node.description }}</p>

      <!-- 富文本内容展示 -->
      <div v-if="node.content" class="node-content" v-html="node.content"></div>

      <!-- 附件列表 -->
      <div v-if="node.attachments && node.attachments.length > 0" class="node-attachments">
        <span class="attach-label">附件：</span>
        <el-tag
          v-for="att in node.attachments"
          :key="att.id"
          size="small"
          closable
          @close="handleDeleteAttachment(att.id)"
          style="margin-right: 6px"
        >
          {{ att.filename }}
        </el-tag>
      </div>
    </div>

    <!-- 子节点 -->
    <div v-if="node.children && node.children.length > 0" class="child-nodes">
      <NodeItem
        v-for="child in node.children"
        :key="child.id"
        :node="child"
        :task-id="taskId"
        @refresh="$emit('refresh')"
        @add-child="$emit('addChild', $event)"
      />
    </div>

    <!-- 编辑节点对话框 -->
    <el-dialog v-model="showEditNode" title="编辑节点" width="600px">
      <el-form :model="editForm" label-position="top">
        <el-form-item label="节点名称">
          <el-input v-model="editForm.name" />
        </el-form-item>
        <el-form-item label="计划日期">
          <el-date-picker v-model="editForm.planned_date" type="datetime" style="width: 100%" value-format="YYYY-MM-DDTHH:mm:ss" />
        </el-form-item>
        <el-form-item label="工时（小时）">
          <el-input-number v-model="editForm.work_hours" :min="0" :step="0.5" style="width: 100%" />
        </el-form-item>
        <el-form-item label="描述">
          <el-input v-model="editForm.description" type="textarea" :rows="3" />
        </el-form-item>
        <el-form-item label="工作总结（富文本）">
          <div class="rich-editor">
            <QuillEditor
              v-model:content="editForm.content"
              content-type="html"
              :toolbar="richTextToolbar"
              style="height: 200px"
            />
          </div>
        </el-form-item>
        <el-form-item label="上传附件">
          <el-upload
            :action="`/api/v1/tasks/${taskId}/nodes/${node.id}/attachments`"
            :headers="uploadHeaders"
            :on-success="handleUploadSuccess"
            :on-error="handleUploadError"
            multiple
          >
            <el-button size="small">选择文件</el-button>
          </el-upload>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showEditNode = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="handleSaveNode">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, watch } from 'vue'
import { useTaskStore } from '@/stores/tasks'
import { useAuthStore } from '@/stores/auth'
import { ElMessage, ElMessageBox } from 'element-plus'
import { QuillEditor } from '@vueup/vue-quill'
import '@vueup/vue-quill/dist/vue-quill.snow.css'
import dayjs from 'dayjs'

const props = defineProps({
  node: { type: Object, required: true },
  taskId: { type: [Number, String], required: true }
})

const emit = defineEmits(['refresh', 'addChild'])
const taskStore = useTaskStore()
const authStore = useAuthStore()

const localCompleted = ref(props.node.completed)
const showEditNode = ref(false)
const saving = ref(false)

const editForm = reactive({
  name: '',
  description: '',
  content: '',
  planned_date: '',
  work_hours: 0
})

const richTextToolbar = [
  ['bold', 'italic', 'underline', 'strike'],
  ['blockquote', 'code-block'],
  [{ header: 1 }, { header: 2 }],
  [{ list: 'ordered' }, { list: 'bullet' }],
  ['link', 'image'],
  ['clean']
]

const uploadHeaders = {
  Authorization: `Bearer ${authStore.token}`
}

watch(() => props.node.completed, (val) => {
  localCompleted.value = val
})

watch(showEditNode, (val) => {
  if (val) {
    editForm.name = props.node.name
    editForm.description = props.node.description || ''
    editForm.content = props.node.content || ''
    editForm.planned_date = props.node.planned_date || ''
    editForm.work_hours = props.node.work_hours || 0
  }
})

function formatDate(d) {
  return d ? dayjs(d).format('MM-DD HH:mm') : ''
}

async function handleToggleComplete(val) {
  try {
    await taskStore.updateNode(props.taskId, props.node.id, {
      completed: val,
      ...(val ? { completed_at: new Date().toISOString() } : { completed_at: null })
    })
    emit('refresh')
  } catch {
    localCompleted.value = !val
  }
}

async function handleSaveNode() {
  saving.value = true
  try {
    await taskStore.updateNode(props.taskId, props.node.id, editForm)
    ElMessage.success('节点更新成功')
    showEditNode.value = false
    emit('refresh')
  } catch (err) {
    ElMessage.error(err.message || '更新失败')
  } finally {
    saving.value = false
  }
}

async function handleDelete() {
  await ElMessageBox.confirm('确定删除此节点及其子节点？', '确认删除', { type: 'warning' })
  try {
    await taskStore.deleteNode(props.taskId, props.node.id)
    ElMessage.success('节点删除成功')
    emit('refresh')
  } catch (err) {
    ElMessage.error(err.message || '删除失败')
  }
}

async function handleDeleteAttachment(attachmentId) {
  try {
    await taskStore.deleteAttachment(props.taskId, props.node.id, attachmentId)
    ElMessage.success('附件删除成功')
    emit('refresh')
  } catch (err) {
    ElMessage.error(err.message || '删除失败')
  }
}

function handleUploadSuccess() {
  ElMessage.success('上传成功')
  emit('refresh')
}

function handleUploadError() {
  ElMessage.error('上传失败')
}
</script>

<style lang="scss" scoped>
.node-item {
  padding-bottom: 16px;
}

.node-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  flex-wrap: wrap;
  gap: 8px;
}

.node-left {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}

.node-name {
  font-size: 15px;
  font-weight: 500;
  color: #303133;

  &.line-through {
    text-decoration: line-through;
    color: #909399;
  }
}

.node-actions {
  display: flex;
  gap: 4px;
}

.node-desc {
  color: #909399;
  font-size: 13px;
  margin: 6px 0 0 28px;
}

.node-content {
  margin: 8px 0 0 28px;
  padding: 10px;
  background: #fafafa;
  border-radius: 4px;
  font-size: 14px;
  line-height: 1.6;
}

.node-attachments {
  margin: 6px 0 0 28px;
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 4px;

  .attach-label {
    font-size: 12px;
    color: #909399;
  }
}

.child-nodes {
  margin-left: 28px;
  padding-left: 20px;
  border-left: 2px solid #dcdfe6;
}

.rich-editor {
  width: 100%;
}
</style>
