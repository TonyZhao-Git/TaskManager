<template>
  <router-view />
</template>

<script setup>
import { useAuthStore } from '@/stores/auth'

const authStore = useAuthStore()
authStore.checkAuth()
</script>

<style>
#app {
  width: 100%;
  min-height: 100vh;
}
</style>
