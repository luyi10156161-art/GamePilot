<script setup lang="ts">
import { computed, nextTick, ref } from 'vue'
import { Check, Pencil, Plus, Search, Trash2, X } from 'lucide-vue-next'
import { useChatStore } from '@/stores/chat'
import type { ChatSession } from '@/types/api'
import { detectSessionDotColor } from '@/utils/gameArtwork'

const emit = defineEmits<{
  requestDeleteSession: [session: ChatSession]
  requestResetAll: []
  closeMobileDrawer: []
}>()

const chat = useChatStore()

const editingId = ref('')
const editingTitle = ref('')
const editInputRef = ref<HTMLInputElement | null>(null)

function formatShortTime(dtStr: string): string {
  if (!dtStr) return ''
  const today = new Date().toISOString().slice(0, 10)
  if (dtStr.startsWith(today)) {
    return dtStr.slice(11, 16)
  }
  return dtStr.slice(5, 10)
}

const groupedSessions = computed(() => {
  const today = new Date().toISOString().slice(0, 10)
  const sevenDaysAgo = new Date(Date.now() - 7 * 86400 * 1000).toISOString().slice(0, 10)

  const todayList: ChatSession[] = []
  const weekList: ChatSession[] = []
  const olderList: ChatSession[] = []

  for (const s of chat.filteredSessions) {
    const day = (s.updated_at || s.created_at || '').slice(0, 10)
    if (!day || day >= today) {
      todayList.push(s)
    } else if (day >= sevenDaysAgo) {
      weekList.push(s)
    } else {
      olderList.push(s)
    }
  }

  return [
    { label: '今天', items: todayList },
    { label: '近 7 天', items: weekList },
    { label: '更早', items: olderList },
  ].filter((g) => g.items.length > 0)
})

async function startEdit(s: ChatSession) {
  editingId.value = s.id
  editingTitle.value = s.title
  await nextTick()
  editInputRef.value?.focus()
  editInputRef.value?.select()
}

function cancelEdit() {
  editingId.value = ''
  editingTitle.value = ''
}

async function commitEdit(sessionId: string) {
  if (!editingTitle.value.trim()) {
    cancelEdit()
    return
  }
  await chat.renameSession(sessionId, editingTitle.value)
  cancelEdit()
}

async function handleSelect(sessionId: string) {
  if (editingId.value === sessionId) return
  await chat.selectSession(sessionId)
  emit('closeMobileDrawer')
}

async function handleCreateNew() {
  await chat.createNewSession(true)
  emit('closeMobileDrawer')
}
</script>

<template>
  <aside
    class="w-[252px] shrink-0 bg-panel border-r border-subtle flex flex-col h-full overflow-hidden"
    aria-label="历史对话列表"
  >
    <!-- Top Actions -->
    <div class="shrink-0 p-3 border-b border-subtle flex flex-col gap-2">
      <div class="flex items-center gap-2">
        <button
          type="button"
          class="gp-pressable flex-1 h-9 rounded-sm border border-edge bg-elevated px-3 text-[13px] font-semibold text-primary hover:border-accent hover:bg-selected inline-flex items-center justify-center gap-1.5"
          @click="handleCreateNew"
        >
          <Plus class="size-4 text-discount-fg" aria-hidden="true" />
          <span>新建对话</span>
        </button>

        <button
          type="button"
          aria-label="关闭历史对话栏"
          class="lg:hidden size-9 shrink-0 rounded-sm border border-subtle bg-card grid place-items-center text-secondary hover:text-primary"
          @click="emit('closeMobileDrawer')"
        >
          <X class="size-4" aria-hidden="true" />
        </button>
      </div>

      <div class="relative">
        <Search class="size-3.5 text-muted absolute left-2.5 top-1/2 -translate-y-1/2 pointer-events-none" aria-hidden="true" />
        <input
          v-model="chat.sessionSearch"
          type="search"
          aria-label="筛选历史会话"
          placeholder="筛选历史会话"
          class="h-9 sm:h-8 w-full rounded-sm border border-subtle bg-inset pl-7 pr-2.5 text-sm sm:text-xs text-primary placeholder:text-muted outline-none focus:border-accent"
        />
      </div>
    </div>

    <!-- Sessions List -->
    <div class="gp-scroll flex-1 overflow-y-auto px-2 py-2.5">
      <!-- Loading Skeleton -->
      <div
        v-if="chat.loadingSessions"
        role="status"
        aria-busy="true"
        aria-label="正在加载历史会话"
        class="flex flex-col gap-2 px-1"
      >
        <div v-for="n in 4" :key="n" class="gp-skeleton h-12 rounded-sm" />
      </div>

      <!-- Empty Search State -->
      <div
        v-else-if="groupedSessions.length === 0"
        class="px-3 py-8 text-center text-xs text-muted"
      >
        {{ chat.sessionSearch ? '未找到匹配的历史会话' : '暂无历史对话，点击上方新建对话开始' }}
      </div>

      <!-- Grouped Items -->
      <div v-else class="flex flex-col gap-3">
        <div v-for="group in groupedSessions" :key="group.label" class="flex flex-col gap-0.5">
          <div class="px-2 py-1 text-xs font-medium text-muted">
            {{ group.label }}
          </div>

          <div
            v-for="item in group.items"
            :key="item.id"
            class="group rounded-sm border transition-colors"
            :class="
              item.id === chat.activeSessionId
                ? 'border-accent bg-selected shadow-[inset_0_1px_0_rgba(255,255,255,0.05)]'
                : 'border-transparent hover:bg-white/[0.035]'
            "
          >
            <!-- Inline Rename Mode -->
            <form
              v-if="editingId === item.id"
              class="flex items-center gap-1 p-1.5"
              @submit.prevent="commitEdit(item.id)"
            >
              <input
                ref="editInputRef"
                v-model="editingTitle"
                type="text"
                maxlength="100"
                aria-label="修改会话标题"
                class="h-7 min-w-0 flex-1 rounded-xs border border-accent bg-inset px-2 text-xs text-primary outline-none"
                @keydown.esc.stop="cancelEdit"
              />
              <button
                type="submit"
                aria-label="保存标题"
                class="size-6 grid place-items-center rounded-xs text-ok hover:bg-elevated"
              >
                <Check class="size-3.5" aria-hidden="true" />
              </button>
              <button
                type="button"
                aria-label="取消修改"
                class="size-6 grid place-items-center rounded-xs text-muted hover:bg-elevated"
                @click="cancelEdit"
              >
                <X class="size-3.5" aria-hidden="true" />
              </button>
            </form>

            <!-- Normal Session Row -->
            <div v-else class="grid grid-cols-[1fr_auto] items-center gap-1 pr-1.5">
              <button
                type="button"
                class="min-w-0 text-left px-2.5 py-2"
                @click="handleSelect(item.id)"
              >
                <div
                  class="truncate text-[13px] text-primary mb-0.5"
                  :class="item.id === chat.activeSessionId ? 'font-semibold' : 'font-medium'"
                  :title="item.title"
                >
                  {{ item.title }}
                </div>
                <div class="flex items-center gap-1.5 text-xs text-muted tabular-nums">
                  <span
                    class="size-1.5 rounded-full shrink-0"
                    :style="{ backgroundColor: detectSessionDotColor(item.title) }"
                    aria-hidden="true"
                  />
                  <span>{{ formatShortTime(item.updated_at || item.created_at) }}</span>
                  <span>{{ item.message_count }} 条</span>
                </div>
              </button>

              <div
                class="inline-flex items-center gap-0.5 opacity-0 [@media(hover:none)]:opacity-85 group-hover:opacity-100 group-focus-within:opacity-100 transition-opacity"
                :class="item.id === chat.activeSessionId ? 'opacity-100' : ''"
              >
                <button
                  type="button"
                  aria-label="重命名会话"
                  class="size-8 sm:size-6 grid place-items-center rounded-xs text-muted hover:bg-elevated hover:text-primary"
                  @click.stop="startEdit(item)"
                >
                  <Pencil class="size-3" aria-hidden="true" />
                </button>
                <button
                  type="button"
                  aria-label="删除会话"
                  class="size-8 sm:size-6 grid place-items-center rounded-xs text-muted hover:bg-elevated hover:text-danger"
                  @click.stop="emit('requestDeleteSession', item)"
                >
                  <Trash2 class="size-3" aria-hidden="true" />
                </button>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- Bottom Summary & Reset -->
    <div class="shrink-0 border-t border-subtle px-3 py-2.5 flex items-center justify-between text-xs text-muted tabular-nums">
      <span>共 {{ chat.sessions.length }} 个会话</span>
      <button
        type="button"
        class="rounded-xs px-2 py-1.5 sm:px-1.5 sm:py-0.5 text-muted hover:text-danger hover:bg-white/[0.04] transition-colors"
        @click="emit('requestResetAll')"
      >
        重置全部记忆
      </button>
    </div>
  </aside>
</template>
