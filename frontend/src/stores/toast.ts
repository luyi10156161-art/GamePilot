import { ref } from 'vue'
import { defineStore } from 'pinia'
import type { ToastItem, ToastScope } from '@/types/api'

export const useToastStore = defineStore('toast', () => {
  const items = ref<ToastItem[]>([])
  let seq = 1

  function push(
    message: string,
    tone: ToastItem['tone'] = 'info',
    scope: ToastScope = 'global',
  ) {
    const id = seq++
    // Deduplicate identical consecutive transient prompts
    items.value = items.value.filter(
      (t) => !(t.message === message && t.tone === tone && t.tone !== 'error'),
    )
    items.value.push({ id, message, tone, scope })
    // Critical error messages stay until dismissed; transient feedback auto-dismisses in 2.6s
    if (tone !== 'error') {
      window.setTimeout(() => dismiss(id), 2600)
    }
  }

  function dismiss(id: number) {
    items.value = items.value.filter((t) => t.id !== id)
  }

  function clearTransientForScope(nextScope: ToastScope) {
    items.value = items.value.filter(
      (t) => t.tone === 'error' || t.scope === 'global' || t.scope === nextScope,
    )
  }

  return {
    items,
    push,
    dismiss,
    clearTransientForScope,
  }
})
