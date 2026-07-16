import { defineStore } from 'pinia'
import { ref } from 'vue'
import api from '@/utils/api'

export const useTaskStore = defineStore('tasks', () => {
  const tasks = ref([])
  const currentTask = ref(null)
  const pagination = ref({ total: 0, page: 1, per_page: 20, pages: 0 })
  const loading = ref(false)

  async function fetchTasks(params = {}) {
    loading.value = true
    try {
      const data = await api.get('/tasks', { params })
      tasks.value = data.data.tasks
      pagination.value = {
        total: data.data.total,
        page: data.data.page,
        per_page: data.data.per_page,
        pages: data.data.pages
      }
    } finally {
      loading.value = false
    }
  }

  async function fetchTask(taskId) {
    const data = await api.get(`/tasks/${taskId}`)
    currentTask.value = data.data
    return data.data
  }

  async function createTask(taskData) {
    const data = await api.post('/tasks', taskData)
    return data.data
  }

  async function updateTask(taskId, taskData) {
    const data = await api.put(`/tasks/${taskId}`, taskData)
    return data.data
  }

  async function deleteTask(taskId) {
    await api.delete(`/tasks/${taskId}`)
  }

  async function archiveTask(taskId) {
    const data = await api.post(`/tasks/${taskId}/archive`)
    return data.data
  }

  // 节点操作
  async function createNode(taskId, nodeData) {
    const data = await api.post(`/tasks/${taskId}/nodes`, nodeData)
    return data.data
  }

  async function updateNode(taskId, nodeId, nodeData) {
    const data = await api.put(`/tasks/${taskId}/nodes/${nodeId}`, nodeData)
    return data.data
  }

  async function deleteNode(taskId, nodeId) {
    await api.delete(`/tasks/${taskId}/nodes/${nodeId}`)
  }

  async function fetchNodes(taskId) {
    const data = await api.get(`/tasks/${taskId}/nodes`)
    return data.data
  }

  // 附件操作
  async function uploadAttachment(taskId, nodeId, file) {
    const formData = new FormData()
    formData.append('file', file)
    const data = await api.post(`/tasks/${taskId}/nodes/${nodeId}/attachments`, formData, {
      headers: { 'Content-Type': 'multipart/form-data' }
    })
    return data.data
  }

  async function deleteAttachment(taskId, nodeId, attachmentId) {
    await api.delete(`/tasks/${taskId}/nodes/${nodeId}/attachments/${attachmentId}`)
  }

  return {
    tasks, currentTask, pagination, loading,
    fetchTasks, fetchTask, createTask, updateTask, deleteTask, archiveTask,
    createNode, updateNode, deleteNode, fetchNodes,
    uploadAttachment, deleteAttachment
  }
})
