import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import api from '@/utils/api'

export const useAuthStore = defineStore('auth', () => {
  const token = ref(localStorage.getItem('access_token') || '')
  const refreshToken = ref(localStorage.getItem('refresh_token') || '')
  const user = ref(null)

  const isAuthenticated = computed(() => !!token.value)
  const isAdmin = computed(() => user.value?.roles?.includes('admin') || false)

  async function login(credentials) {
    const data = await api.post('/auth/login', credentials)
    token.value = data.data.access_token
    refreshToken.value = data.data.refresh_token
    user.value = data.data.user
    localStorage.setItem('access_token', token.value)
    localStorage.setItem('refresh_token', refreshToken.value)
    return data
  }

  async function register(userData) {
    const data = await api.post('/auth/register', userData)
    token.value = data.data.access_token
    refreshToken.value = data.data.refresh_token
    user.value = data.data.user
    localStorage.setItem('access_token', token.value)
    localStorage.setItem('refresh_token', refreshToken.value)
    return data
  }

  async function fetchUser() {
    try {
      const data = await api.get('/auth/me')
      user.value = data.data
    } catch {
      logout()
    }
  }

  async function refreshAccessToken() {
    const data = await api.post('/auth/refresh', {}, {
      headers: { Authorization: `Bearer ${refreshToken.value}` }
    })
    token.value = data.data.access_token
    localStorage.setItem('access_token', token.value)
  }

  function logout() {
    token.value = ''
    refreshToken.value = ''
    user.value = null
    localStorage.removeItem('access_token')
    localStorage.removeItem('refresh_token')
  }

  function checkAuth() {
    if (token.value && !user.value) {
      fetchUser()
    }
  }

  return {
    token, refreshToken, user, isAuthenticated, isAdmin,
    login, register, fetchUser, refreshAccessToken, logout, checkAuth
  }
})
