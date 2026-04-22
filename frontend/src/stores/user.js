import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { authApi } from '../api'

export const useUserStore = defineStore('user', () => {
  const user = ref(null)
  const isLoggedIn = computed(() => !!user.value)
  
  async function login(username, password) {
    const response = await authApi.login(username, password)
    user.value = response.data.user
    return response
  }
  
  async function register(username, password, email) {
    const response = await authApi.register(username, password, email)
    return response
  }
  
  async function logout() {
    try {
      await authApi.logout()
    } catch (e) {
      console.error('Logout error:', e)
    }
    user.value = null
  }
  
  async function getCurrentUser() {
    try {
      const response = await authApi.getCurrentUser()
      user.value = response.data.user
      return response
    } catch (e) {
      user.value = null
      throw e
    }
  }
  
  async function updateDailyGoal(goal) {
    const response = await authApi.updateUser({ daily_goal: goal })
    if (user.value) {
      user.value.daily_goal = goal
    }
    return response
  }
  
  return {
    user,
    isLoggedIn,
    login,
    register,
    logout,
    getCurrentUser,
    updateDailyGoal
  }
}, {
  persist: {
    key: 'user-store',
    paths: ['user']
  }
})
