import { computed, ref } from 'vue'
import { defineStore } from 'pinia'
import { apiFetch, streamSSE } from '@/api/client'
import type { ChatMessage, ChatSession, TraceStep } from '@/types/api'
import { useProfileStore } from './profile'
import { useToastStore } from './toast'

export const useChatStore = defineStore('chat', () => {
  const sessions = ref<ChatSession[]>([])
  const activeSessionId = ref<string>('')
  const messages = ref<ChatMessage[]>([])
  const activeTraces = ref<TraceStep[]>([])
  const inspectedMessageId = ref<string | number | null>(null)

  const loadingSessions = ref(false)
  const loadingMessages = ref(false)
  const isStreaming = ref(false)
  const sessionSearch = ref('')
  const error = ref('')

  let abortCtrl: AbortController | null = null

  const activeSession = computed(
    () => sessions.value.find((s) => s.id === activeSessionId.value) || null,
  )

  const filteredSessions = computed(() => {
    const q = sessionSearch.value.trim().toLowerCase()
    if (!q) return sessions.value
    return sessions.value.filter((s) => s.title.toLowerCase().includes(q))
  })

  const currentRouteMode = computed(() => {
    const routerTrace = activeTraces.value.find((t) => t.step.includes('路由'))
    if (!routerTrace) {
      const hasPlanner = activeTraces.value.some((t) => t.step.includes('Planner'))
      return hasPlanner ? 'Planner 规划通道（含依赖）' : activeTraces.value.length ? '快速通道（直连/并行）' : ''
    }
    const parts = routerTrace.detail.split('路由模式:')
    return parts[1]?.trim() || '快速通道（直连/并行）'
  })

  const totalElapsed = computed(() =>
    activeTraces.value.reduce((acc, t) => acc + Number(t.elapsed || 0), 0),
  )

  function syncLatestTracesFromMessages(list: ChatMessage[]) {
    for (let i = list.length - 1; i >= 0; i--) {
      const m = list[i]
      if (m.role === 'assistant' && m.meta?.traces?.length) {
        activeTraces.value = m.meta.traces
        inspectedMessageId.value = m.id
        return
      }
    }
    activeTraces.value = []
    inspectedMessageId.value = null
  }

  async function loadSessions(selectFirst = true) {
    loadingSessions.value = true
    error.value = ''
    try {
      const res = await apiFetch<{ sessions: ChatSession[] }>('/api/sessions')
      sessions.value = res.sessions || []
      if (selectFirst) {
        if (sessions.value.length > 0) {
          const targetId =
            sessions.value.find((s) => s.id === activeSessionId.value)?.id || sessions.value[0].id
          await selectSession(targetId)
        } else {
          await createNewSession(false)
        }
      }
    } catch (err) {
      error.value = err instanceof Error ? err.message : '加载历史会话列表失败'
    } finally {
      loadingSessions.value = false
    }
  }

  async function createNewSession(notify = false): Promise<ChatSession | null> {
    if (isStreaming.value) stopStreaming()
    const toast = useToastStore()
    try {
      const res = await apiFetch<{ session: ChatSession }>('/api/sessions', {
        method: 'POST',
        body: JSON.stringify({ title: '新对话' }),
      })
      sessions.value = [res.session, ...sessions.value.filter((s) => s.id !== res.session.id)]
      activeSessionId.value = res.session.id
      messages.value = []
      activeTraces.value = []
      inspectedMessageId.value = null
      if (notify) toast.push('已开启新对话', 'info', 'chat')
      return res.session
    } catch (err) {
      toast.push(err instanceof Error ? err.message : '新建对话失败', 'error', 'chat')
      return null
    }
  }

  async function selectSession(sessionId: string) {
    if (!sessionId) return
    if (isStreaming.value) stopStreaming()
    activeSessionId.value = sessionId
    loadingMessages.value = true
    error.value = ''
    try {
      const res = await apiFetch<{ session: ChatSession; messages: ChatMessage[] }>(
        `/api/sessions/${encodeURIComponent(sessionId)}/messages`,
      )
      messages.value = res.messages || []
      syncLatestTracesFromMessages(messages.value)
    } catch (err) {
      error.value = err instanceof Error ? err.message : '加载会话消息失败'
    } finally {
      loadingMessages.value = false
    }
  }

  async function renameSession(sessionId: string, nextTitle: string): Promise<boolean> {
    const clean = nextTitle.trim()
    if (!clean) return false
    const toast = useToastStore()
    try {
      const res = await apiFetch<{ session: ChatSession }>(
        `/api/sessions/${encodeURIComponent(sessionId)}`,
        {
          method: 'PATCH',
          body: JSON.stringify({ title: clean }),
        },
      )
      sessions.value = sessions.value.map((s) => (s.id === sessionId ? res.session : s))
      toast.push('已更新会话标题', 'success', 'chat')
      return true
    } catch (err) {
      toast.push(err instanceof Error ? err.message : '重命名会话失败', 'error', 'chat')
      return false
    }
  }

  async function deleteSession(sessionId: string): Promise<boolean> {
    if (isStreaming.value && activeSessionId.value === sessionId) {
      stopStreaming()
    }
    const toast = useToastStore()
    try {
      await apiFetch(`/api/sessions/${encodeURIComponent(sessionId)}`, {
        method: 'DELETE',
      })
      sessions.value = sessions.value.filter((s) => s.id !== sessionId)
      if (activeSessionId.value === sessionId) {
        if (sessions.value.length > 0) {
          await selectSession(sessions.value[0].id)
        } else {
          await createNewSession(false)
        }
      }
      toast.push('已删除该历史会话', 'info', 'chat')
      return true
    } catch (err) {
      toast.push(err instanceof Error ? err.message : '删除会话失败', 'error', 'chat')
      return false
    }
  }

  async function clearCurrentSession(): Promise<boolean> {
    if (!activeSessionId.value) return false
    if (isStreaming.value) stopStreaming()
    const toast = useToastStore()
    try {
      await apiFetch(
        `/api/memory?scope=chat&session_id=${encodeURIComponent(activeSessionId.value)}`,
        { method: 'DELETE' },
      )
      messages.value = []
      activeTraces.value = []
      inspectedMessageId.value = null
      sessions.value = sessions.value.map((s) =>
        s.id === activeSessionId.value ? { ...s, title: '新对话', message_count: 0 } : s,
      )
      toast.push('已清空当前会话记录', 'info', 'chat')
      return true
    } catch (err) {
      toast.push(err instanceof Error ? err.message : '清空会话失败', 'error', 'chat')
      return false
    }
  }

  async function resetAllMemory(): Promise<boolean> {
    if (isStreaming.value) stopStreaming()
    const toast = useToastStore()
    const profileStore = useProfileStore()
    try {
      await apiFetch('/api/memory?scope=all', { method: 'DELETE' })
      profileStore.resetLocal()
      sessions.value = []
      messages.value = []
      activeTraces.value = []
      inspectedMessageId.value = null
      await createNewSession(false)
      toast.push('已重置全部历史会话与玩家画像记忆', 'info', 'chat')
      return true
    } catch (err) {
      toast.push(err instanceof Error ? err.message : '重置记忆失败', 'error', 'chat')
      return false
    }
  }

  function inspectMessageTraces(msg: ChatMessage) {
    if (msg.meta?.traces?.length) {
      activeTraces.value = msg.meta.traces
      inspectedMessageId.value = msg.id
    }
  }

  function stopStreaming() {
    if (abortCtrl) {
      abortCtrl.abort()
      abortCtrl = null
    }
    isStreaming.value = false
  }

  async function sendMessage(text: string, imageFile?: File | null) {
    const cleanText = text.trim()
    if ((!cleanText && !imageFile) || isStreaming.value) return

    if (!activeSessionId.value) {
      const created = await createNewSession(false)
      if (!created) return
    }

    const sid = activeSessionId.value
    const displayPrompt = cleanText || '请结合这张游戏截图分析局面并给出攻略建议'
    const localPreview = imageFile ? URL.createObjectURL(imageFile) : undefined

    const nowStr = new Date().toTimeString().slice(0, 5)
    const userMsg: ChatMessage = {
      id: `u-${Date.now()}`,
      session_id: sid,
      role: 'user',
      content: displayPrompt,
      created_at: nowStr,
      localImagePreview: localPreview,
      meta: imageFile
        ? { has_image: true, image_name: imageFile.name }
        : null,
    }

    const botMsgId = `a-${Date.now() + 1}`
    const botMsg: ChatMessage = {
      id: botMsgId,
      session_id: sid,
      role: 'assistant',
      content: '',
      created_at: nowStr,
      streaming: true,
      meta: { traces: [], cards: [] },
    }

    messages.value.push(userMsg, botMsg)
    activeTraces.value = []
    inspectedMessageId.value = botMsgId
    isStreaming.value = true
    error.value = ''

    abortCtrl = new AbortController()
    const profileStore = useProfileStore()

    const findBot = () => messages.value.find((m) => m.id === botMsgId)

    try {
      const onEvent = (ev: Parameters<Parameters<typeof streamSSE>[2]>[0]) => {
        const targetBot = findBot()
        if (!targetBot) return

        if (ev.type === 'session') {
          const updated = ev.session
          const exists = sessions.value.some((s) => s.id === updated.id)
          if (exists) {
            sessions.value = [
              updated,
              ...sessions.value.filter((s) => s.id !== updated.id),
            ]
          } else {
            sessions.value = [updated, ...sessions.value]
          }
          activeSessionId.value = updated.id
        } else if (ev.type === 'trace') {
          const stepObj: TraceStep = {
            step: ev.step,
            detail: ev.detail,
            elapsed: ev.elapsed,
          }
          activeTraces.value = [...activeTraces.value, stepObj]
          targetBot.meta = {
            ...(targetBot.meta || {}),
            traces: [...activeTraces.value],
          }
        } else if (ev.type === 'profile') {
          profileStore.applySSEProfile(ev.data, ev.updated_keys)
        } else if (ev.type === 'token') {
          targetBot.content += ev.content
        } else if (ev.type === 'cards') {
          targetBot.meta = {
            ...(targetBot.meta || {}),
            cards: ev.products || [],
          }
        } else if (ev.type === 'done') {
          targetBot.streaming = false
        }
      }

      if (imageFile) {
        const fd = new FormData()
        fd.append('message', cleanText)
        fd.append('session_id', sid)
        fd.append('image', imageFile)
        await streamSSE('/api/chat/vision-stream', fd, onEvent, abortCtrl.signal)
      } else {
        await streamSSE(
          '/api/chat/stream',
          { message: cleanText, session_id: sid },
          onEvent,
          abortCtrl.signal,
        )
      }

      // Bump message count locally
      sessions.value = sessions.value.map((s) =>
        s.id === sid ? { ...s, message_count: (s.message_count || 0) + 2 } : s,
      )
    } catch (err) {
      const targetBot = findBot()
      if (err instanceof DOMException && err.name === 'AbortError') {
        if (targetBot) {
          targetBot.streaming = false
          if (!targetBot.content) {
            targetBot.content = '已手动停止本次生成。'
          }
        }
      } else {
        const msg = err instanceof Error ? err.message : '对话请求中断，请检查后端与 A2A 服务是否已启动'
        if (targetBot) {
          targetBot.streaming = false
          targetBot.errorText = msg
        }
      }
    } finally {
      const targetBot = findBot()
      if (targetBot) targetBot.streaming = false
      isStreaming.value = false
      abortCtrl = null
    }
  }

  function resetLocal() {
    stopStreaming()
    sessions.value = []
    activeSessionId.value = ''
    messages.value = []
    activeTraces.value = []
    inspectedMessageId.value = null
    sessionSearch.value = ''
    error.value = ''
  }

  return {
    sessions,
    filteredSessions,
    activeSessionId,
    activeSession,
    messages,
    activeTraces,
    inspectedMessageId,
    currentRouteMode,
    totalElapsed,
    loadingSessions,
    loadingMessages,
    isStreaming,
    sessionSearch,
    error,
    loadSessions,
    createNewSession,
    selectSession,
    renameSession,
    deleteSession,
    clearCurrentSession,
    resetAllMemory,
    inspectMessageTraces,
    sendMessage,
    stopStreaming,
    resetLocal,
  }
})
