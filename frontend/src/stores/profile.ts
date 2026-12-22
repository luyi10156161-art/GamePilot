import { ref } from 'vue'
import { defineStore } from 'pinia'
import { apiFetch } from '@/api/client'
import type { PlayerProfile } from '@/types/api'
import { formatProfileKey } from '@/utils/gameArtwork'
import { useToastStore } from './toast'

export const useProfileStore = defineStore('profile', () => {
  const profile = ref<PlayerProfile>({})
  const loading = ref(false)
  const saving = ref(false)
  const error = ref('')
  const highlightedKeys = ref<string[]>([])
  const autoNote = ref('')

  let highlightTimer: number | undefined

  function markHighlighted(keys: string[], note: string) {
    highlightedKeys.value = keys
    autoNote.value = note
    if (highlightTimer) window.clearTimeout(highlightTimer)
    highlightTimer = window.setTimeout(() => {
      highlightedKeys.value = []
    }, 2600)
  }

  async function fetchProfile() {
    loading.value = true
    error.value = ''
    try {
      const res = await apiFetch<{ username: string; profile: PlayerProfile }>('/api/profile')
      profile.value = res.profile || {}
    } catch (err) {
      error.value = err instanceof Error ? err.message : '加载玩家画像失败'
    } finally {
      loading.value = false
    }
  }

  async function saveEntry(key: string, value: string): Promise<boolean> {
    const cleanKey = key.trim()
    const cleanVal = value.trim()
    if (!cleanKey || !cleanVal) return false
    saving.value = true
    const toast = useToastStore()
    try {
      const res = await apiFetch<{ profile: PlayerProfile }>('/api/profile', {
        method: 'PUT',
        body: JSON.stringify({ updates: { [cleanKey]: cleanVal } }),
      })
      profile.value = res.profile || {}
      markHighlighted([cleanKey], `已保存「${formatProfileKey(cleanKey)}」`)
      toast.push(`已保存玩家配置：${formatProfileKey(cleanKey)}`, 'success', 'chat')
      return true
    } catch (err) {
      toast.push(err instanceof Error ? err.message : '保存玩家配置失败', 'error', 'chat')
      return false
    } finally {
      saving.value = false
    }
  }

  async function removeEntry(key: string): Promise<boolean> {
    const toast = useToastStore()
    try {
      const res = await apiFetch<{ profile: PlayerProfile }>(
        `/api/profile/${encodeURIComponent(key)}`,
        { method: 'DELETE' },
      )
      profile.value = res.profile || {}
      toast.push(`已移除「${formatProfileKey(key)}」`, 'info', 'chat')
      return true
    } catch (err) {
      toast.push(err instanceof Error ? err.message : '删除配置项失败', 'error', 'chat')
      return false
    }
  }

  function applySSEProfile(nextProfile: PlayerProfile, updatedKeys?: string[]) {
    const prev = profile.value
    const changed =
      updatedKeys && updatedKeys.length
        ? updatedKeys
        : Object.keys(nextProfile).filter((k) => prev[k] !== nextProfile[k])
    profile.value = nextProfile
    if (changed.length) {
      const labels = changed.map(formatProfileKey).join('、')
      markHighlighted(changed, `已自动抽取并更新：${labels}`)
    }
  }

  function resetLocal() {
    profile.value = {}
    highlightedKeys.value = []
    autoNote.value = ''
    error.value = ''
  }

  return {
    profile,
    loading,
    saving,
    error,
    highlightedKeys,
    autoNote,
    fetchProfile,
    saveEntry,
    removeEntry,
    applySSEProfile,
    resetLocal,
  }
})
