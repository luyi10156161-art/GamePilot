import { computed, ref } from 'vue'
import { defineStore } from 'pinia'
import {
  apiFetch,
  clearAuthStorage,
  getStoredToken,
  getStoredUsername,
  onUnauthorized,
  saveAuthStorage,
} from '@/api/client'
import { useToastStore } from './toast'

export const useAuthStore = defineStore('auth', () => {
  const token = ref<string>(getStoredToken())
  const username = ref<string>(getStoredUsername())
  const loading = ref(false)
  const errorMessage = ref('')

  const isAuthenticated = computed(() => Boolean(token.value && username.value))

  onUnauthorized(() => {
    const hadSession = Boolean(token.value)
    logout()
    if (hadSession) {
      errorMessage.value = '登录状态已过期，请重新输入账号密码'
    }
  })

  async function login(user: string, pass: string): Promise<boolean> {
    loading.value = true
    errorMessage.value = ''
    try {
      const data = await apiFetch<{ token: string; username: string }>('/api/login', {
        method: 'POST',
        body: JSON.stringify({ username: user.trim(), password: pass }),
      })
      token.value = data.token
      username.value = data.username
      saveAuthStorage(data.token, data.username)
      return true
    } catch (err) {
      errorMessage.value = err instanceof Error ? err.message : '登录请求失败，请检查网络或服务状态'
      return false
    } finally {
      loading.value = false
    }
  }

  function logout(notify = false) {
    token.value = ''
    username.value = ''
    clearAuthStorage()
    const toast = useToastStore()
    toast.clearTransientForScope('auth')
    if (notify) {
      toast.push('已退出当前账号', 'info', 'auth')
    }
  }

  return {
    token,
    username,
    loading,
    errorMessage,
    isAuthenticated,
    login,
    logout,
  }
})
