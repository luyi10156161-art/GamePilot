<script setup lang="ts">
import { nextTick, ref, watch } from 'vue'
import {
  ArrowDown,
  ImagePlus,
  PanelLeft,
  PanelRight,
  Send,
  Square,
  Trash2,
  X,
} from 'lucide-vue-next'
import { useChatStore } from '@/stores/chat'
import { useToastStore } from '@/stores/toast'
import type { Product } from '@/types/api'
import GameCoverArt from './GameCoverArt.vue'
import ChatMessageCard from './ChatMessageCard.vue'

defineProps<{
  leftOpen: boolean
  rightOpen: boolean
}>()

const emit = defineEmits<{
  toggleLeft: []
  toggleRight: []
  buyProduct: [product: Product]
  openStore: []
  previewImage: [src: string, alt: string]
  requestClearChat: []
}>()

const chat = useChatStore()
const toast = useToastStore()

const draft = ref('')
const pickedImage = ref<File | null>(null)
const pickedPreviewUrl = ref('')
const isDraggingOver = ref(false)

const scrollEl = ref<HTMLElement | null>(null)
const textareaEl = ref<HTMLTextAreaElement | null>(null)
const fileInputEl = ref<HTMLInputElement | null>(null)
const userScrolledUp = ref(false)
const textareaOverflow = ref(false)

const SCENARIO_CARDS = [
  {
    theme: 'bmw' as const,
    objectPos: 'center 42%',
    bannerLabel: '黑神话：悟空',
    badge: '配置 · 攻略 · 折扣',
    title: 'RTX 4060 笔记本能流畅玩吗？',
    desc: '测配置，查虎先锋打法和正版激活码折扣。',
    prompt:
      '4060笔记本16G内存带得动黑神话吗？如果能流畅玩，我手残党卡在虎先锋，给一套稳健逃课攻略，顺便看看有没有便宜正版CDKey',
    action: 'prompt' as const,
  },
  {
    theme: 'pbz' as const,
    objectPos: '62% 38%',
    bannerLabel: '影之刃',
    badge: '配装 · 外设',
    title: '新手玩绝影，技能链怎么配？',
    desc: '搭配技能和心法，挑一款适合连招的手柄。',
    prompt: '影之刃新手玩绝影怎么配技能链和心法？顺便推个好用的动作手柄',
    action: 'prompt' as const,
  },
  {
    theme: 'tft' as const,
    objectPos: '60% 35%',
    bannerLabel: '云顶之弈',
    badge: '阵容 · PBE 专线',
    title: '当前版本用什么阵容上分？',
    desc: '查看近期强势阵容和美测服加速器推荐。',
    prompt: '云顶之弈最新版本什么阵容上分稳？想玩PBE美测服有什么加速器推荐？',
    action: 'prompt' as const,
  },
  {
    theme: 'vision' as const,
    objectPos: '65% 36%',
    bannerLabel: '截图分析',
    badge: 'VL 多模态识图',
    title: '上传截图，看看哪里能改进',
    desc: '发来棋盘、装备或技能链截图，获取调整建议。',
    prompt: '请帮我分析这张游戏截图中的当前局面、配装或散件，并给出针对性调整攻略。',
    action: 'upload' as const,
  },
]

const QUICK_CHIPS = [
  { label: '绝影技能链', prompt: '影之刃绝影技能链与手柄推荐' },
  { label: '云顶上分阵容', prompt: '云顶之弈最新版本阵容 + PBE 加速' },
  { label: '艾尔登法环史低', prompt: '查艾尔登法环全平台史低价格' },
]

function onScroll() {
  const el = scrollEl.value
  if (!el) return
  const distFromBottom = el.scrollHeight - el.scrollTop - el.clientHeight
  userScrolledUp.value = distFromBottom > 96
}

async function scrollToBottom(force = false) {
  await nextTick()
  const el = scrollEl.value
  if (!el) return
  if (force || !userScrolledUp.value) {
    el.scrollTop = el.scrollHeight
    userScrolledUp.value = false
  }
}

watch(
  () => chat.messages.length,
  () => scrollToBottom(true),
)

watch(
  () => chat.messages[chat.messages.length - 1]?.content,
  () => scrollToBottom(false),
)

function resizeTextarea() {
  const ta = textareaEl.value
  if (!ta) return
  ta.style.height = 'auto'
  const sh = ta.scrollHeight
  textareaOverflow.value = sh > 144
  ta.style.height = `${Math.min(144, Math.max(36, sh))}px`
}

function attachImageFile(file: File | null | undefined) {
  if (!file) return
  if (!file.type.startsWith('image/')) {
    toast.push('仅支持上传 PNG、JPG 或 WebP 格式的游戏截图', 'error', 'chat')
    return
  }
  if (file.size > 8 * 1024 * 1024) {
    toast.push('图片超过 8 MB 上限，请压缩或裁剪后重新选择', 'error', 'chat')
    return
  }
  if (pickedPreviewUrl.value) {
    URL.revokeObjectURL(pickedPreviewUrl.value)
  }
  pickedImage.value = file
  pickedPreviewUrl.value = URL.createObjectURL(file)
}

function clearPickedImage() {
  pickedImage.value = null
  pickedPreviewUrl.value = ''
  if (fileInputEl.value) fileInputEl.value.value = ''
}

function onFileChange(e: Event) {
  const input = e.target as HTMLInputElement
  attachImageFile(input.files?.[0])
}

function onPaste(e: ClipboardEvent) {
  const items = e.clipboardData?.items
  if (!items) return
  for (const item of items) {
    if (item.type.startsWith('image/')) {
      const f = item.getAsFile()
      if (f) {
        e.preventDefault()
        attachImageFile(f)
        toast.push('已粘贴剪贴板截图，输入问题后即可发送', 'info', 'chat')
        return
      }
    }
  }
}

function onDrop(e: DragEvent) {
  isDraggingOver.value = false
  const f = e.dataTransfer?.files?.[0]
  if (f) attachImageFile(f)
}

/**
 * Chinese IME safe Enter handler (ui-ux-pro-max ime-composition-enter rule):
 * Never fire submit while IME composition is active (isComposing / keyCode 229).
 */
function onTextareaKeydown(e: KeyboardEvent) {
  if (e.key !== 'Enter' || e.shiftKey || e.ctrlKey || e.metaKey || e.altKey) return
  if (e.isComposing || e.keyCode === 229) return
  e.preventDefault()
  if (!e.repeat) {
    submitPrompt()
  }
}

async function submitPrompt() {
  if (chat.isStreaming) return
  const text = draft.value.trim()
  const img = pickedImage.value
  if (!text && !img) return

  draft.value = ''
  pickedImage.value = null
  pickedPreviewUrl.value = ''
  if (fileInputEl.value) fileInputEl.value.value = ''
  await nextTick()
  resizeTextarea()

  userScrolledUp.value = false
  await chat.sendMessage(text, img)
}

function triggerScenario(card: (typeof SCENARIO_CARDS)[number]) {
  if (card.action === 'upload') {
    if (!draft.value.trim()) draft.value = card.prompt
    fileInputEl.value?.click()
    nextTick(resizeTextarea)
    textareaEl.value?.focus()
    return
  }
  draft.value = card.prompt
  submitPrompt()
}

function useQuickChip(promptText: string) {
  draft.value = promptText
  submitPrompt()
}
</script>

<template>
  <section
    class="relative flex-1 min-w-0 flex flex-col h-full overflow-hidden bg-canvas"
    @dragover.prevent="isDraggingOver = true"
    @dragleave.self="isDraggingOver = false"
    @drop.prevent="onDrop"
  >
    <!-- Drag-and-drop Overlay -->
    <div
      v-if="isDraggingOver"
      class="pointer-events-none absolute inset-3 z-20 rounded-md border-2 border-dashed border-accent bg-canvas/90 grid place-items-center"
    >
      <div class="text-center">
        <ImagePlus class="size-8 text-accent mx-auto mb-2" aria-hidden="true" />
        <p class="m-0 text-sm font-semibold text-primary">松开鼠标附加游戏截图（最大 8 MB）</p>
      </div>
    </div>

    <!-- Top Session Sub-Toolbar -->
    <div class="h-[46px] md:h-[42px] shrink-0 border-b border-subtle bg-panel/60 px-3.5 md:px-5 flex items-center justify-between gap-3">
      <div class="flex items-center gap-2.5 min-w-0">
        <button
          type="button"
          :aria-pressed="leftOpen"
          aria-label="切换历史对话栏"
          class="h-9 md:h-8 inline-flex items-center gap-1.5 rounded-sm border px-2.5 text-xs font-medium whitespace-nowrap transition-colors"
          :class="
            leftOpen
              ? 'border-edge bg-elevated text-primary'
              : 'border-subtle bg-inset text-secondary hover:text-primary hover:border-strong'
          "
          @click="emit('toggleLeft')"
        >
          <PanelLeft class="size-3.5" aria-hidden="true" />
          <span>历史</span>
        </button>

        <h1
          v-if="chat.messages.length > 0"
          class="m-0 min-w-0 truncate whitespace-nowrap text-[13px] font-semibold text-primary"
        >
          {{ chat.activeSession?.title || '当前对话' }}
        </h1>
        <span v-else class="truncate text-[13px] font-semibold text-primary">
          {{ chat.activeSession?.title || '新对话' }}
        </span>
      </div>

      <div class="flex items-center gap-2 shrink-0">
        <button
          v-if="chat.messages.length > 0"
          type="button"
          class="h-9 md:h-8 inline-flex items-center gap-1 rounded-xs px-2.5 sm:px-2 text-xs text-muted hover:text-primary hover:bg-white/[0.04] transition-colors"
          @click="emit('requestClearChat')"
        >
          <Trash2 class="size-3.5" aria-hidden="true" />
          <span class="hidden sm:inline">清空本会话</span>
        </button>

        <button
          type="button"
          :aria-pressed="rightOpen"
          aria-label="切换画像与协作轨迹栏"
          class="h-9 md:h-8 inline-flex items-center gap-1.5 rounded-sm border px-2.5 text-xs font-medium whitespace-nowrap transition-colors"
          :class="
            rightOpen
              ? 'border-edge bg-elevated text-primary'
              : 'border-subtle bg-inset text-secondary hover:text-primary hover:border-strong'
          "
          @click="emit('toggleRight')"
        >
          <span>画像与轨迹</span>
          <PanelRight class="size-3.5" aria-hidden="true" />
        </button>
      </div>
    </div>

    <!-- Scrollable Thread Wrapper (keeps Toast & Jump-to-latest structurally anchored between subbar and composer) -->
    <div class="relative flex-1 min-h-0 flex flex-col">
      <slot name="toast" />

      <div
        ref="scrollEl"
        class="gp-scroll flex-1 overflow-y-auto px-3.5 sm:px-6 py-4"
        @scroll="onScroll"
      >
        <div class="max-w-[780px] mx-auto flex flex-col gap-3.5 min-w-0">
          <!-- Loading Messages Skeleton -->
          <div
            v-if="chat.loadingMessages"
            role="status"
            aria-busy="true"
            class="flex flex-col gap-3 py-4"
          >
            <div class="gp-skeleton self-end h-14 w-3/5 rounded-md" />
            <div class="gp-skeleton h-40 w-full rounded-md" />
          </div>

          <!-- Empty Welcome State with 2x2 Game Cover Scenario Cards -->
          <div
            v-else-if="chat.messages.length === 0"
            class="pt-2 pb-4 flex flex-col gap-4"
          >
            <div>
              <h1 class="text-xl font-semibold tracking-tight text-primary m-0 mb-1.5">
                今天想玩什么？
              </h1>
              <p class="m-0 text-sm text-secondary">
                查价格、测配置、找攻略，或上传截图分析当前局面。
              </p>
            </div>

            <div class="grid grid-cols-1 sm:grid-cols-2 gap-3.5">
              <button
                v-for="card in SCENARIO_CARDS"
                :key="card.title"
                type="button"
                class="gp-card-surface gp-interactive-card flex flex-col overflow-hidden rounded-md text-left"
                @click="triggerScenario(card)"
              >
                <div class="relative aspect-[16/8] w-full overflow-hidden border-b border-subtle bg-inset">
                  <GameCoverArt
                    :theme="card.theme"
                    :object-position="card.objectPos"
                  />
                  <span class="pointer-events-none absolute top-2.5 right-2.5 rounded-xs border border-white/15 bg-canvas/82 px-2 py-0.5 text-[11px] font-medium text-secondary">
                    {{ card.badge }}
                  </span>
                  <div class="pointer-events-none absolute inset-x-0 bottom-0 bg-linear-to-t from-canvas/94 via-canvas/48 to-transparent px-3.5 pt-7 pb-2">
                    <span class="text-sm font-bold tracking-tight text-white drop-shadow-[0_1px_2px_rgba(0,0,0,0.85)]">
                      {{ card.bannerLabel }}
                    </span>
                  </div>
                </div>
                <div class="p-3.5">
                  <div class="text-sm font-semibold text-primary mb-1">
                    {{ card.title }}
                  </div>
                  <p class="m-0 text-[13px] leading-relaxed text-secondary">
                    {{ card.desc }}
                  </p>
                </div>
              </button>
            </div>
          </div>

          <!-- Conversation Messages -->
          <template v-else>
            <ChatMessageCard
              v-for="m in chat.messages"
              :key="m.id"
              :message="m"
              :is-inspected="chat.inspectedMessageId === m.id"
              @buy-product="emit('buyProduct', $event)"
              @open-store="emit('openStore')"
              @preview-image="(src, alt) => emit('previewImage', src, alt)"
              @inspect-traces="chat.inspectMessageTraces($event)"
            />
          </template>
        </div>
      </div>

      <!-- Jump to Latest Floating Button -->
      <button
        v-if="userScrolledUp && chat.messages.length > 0"
        type="button"
        aria-label="滚动至最新回复"
        class="gp-pressable absolute bottom-3 left-1/2 -translate-x-1/2 z-10 h-9 sm:h-8 inline-flex items-center gap-1.5 rounded-full border border-strong bg-elevated/95 backdrop-blur-xs px-3.5 text-xs font-medium text-primary shadow-lg"
        @click="scrollToBottom(true)"
      >
        <ArrowDown class="size-3.5 text-link" aria-hidden="true" />
        <span>回到最新回复</span>
      </button>
    </div>

    <!-- Bottom Multimodal Composer Dock -->
    <div class="shrink-0 border-t border-subtle bg-panel px-3.5 sm:px-6 py-2.5">
      <div class="max-w-[780px] mx-auto flex flex-col gap-2">
        <!-- Attached Screenshot Preview Strip -->
        <div
          v-if="pickedImage"
          class="flex items-center justify-between gap-3 rounded-sm border border-edge bg-inset px-2.5 py-1.5"
        >
          <div class="flex items-center gap-2.5 min-w-0">
            <img
              :src="pickedPreviewUrl"
              alt="待发送游戏截图预览"
              class="h-10 w-16 rounded-xs object-cover border border-subtle shrink-0"
            />
            <div class="min-w-0">
              <div class="truncate text-xs font-semibold text-primary">
                {{ pickedImage.name }}
              </div>
              <div class="text-xs text-muted tabular-nums">
                {{ (pickedImage.size / 1024).toFixed(0) }} KB · 发送后分析截图
              </div>
            </div>
          </div>

          <button
            type="button"
            aria-label="移除待发送截图"
            class="size-9 sm:size-7 shrink-0 grid place-items-center rounded-xs text-muted hover:bg-elevated hover:text-danger"
            @click="clearPickedImage"
          >
            <X class="size-4" aria-hidden="true" />
          </button>
        </div>

        <!-- Quick Example Chips -->
        <div class="flex items-center gap-2 overflow-x-auto no-scrollbar">
          <button
            v-for="chip in QUICK_CHIPS"
            :key="chip.prompt"
            :title="chip.prompt"
            type="button"
            :disabled="chat.isStreaming"
            class="shrink-0 min-h-9 md:min-h-0 rounded-sm border border-subtle bg-card px-3 md:px-2.5 py-2 md:py-1 text-xs text-secondary hover:border-strong hover:text-primary transition-colors whitespace-nowrap"
            @click="useQuickChip(chip.prompt)"
          >
            {{ chip.label }}
          </button>
        </div>

        <!-- Input Box -->
        <div class="flex items-end gap-2 rounded-md border border-edge bg-inset p-1.5 focus-within:border-accent transition-colors">
          <input
            ref="fileInputEl"
            type="file"
            accept="image/png,image/jpeg,image/webp"
            class="hidden"
            @change="onFileChange"
          />

          <button
            type="button"
            :disabled="chat.isStreaming"
            aria-label="上传游戏截图（支持拖拽或 Ctrl+V 粘贴）"
            title="上传游戏截图（支持拖拽或 Ctrl+V 粘贴）"
            class="size-11 md:size-9 shrink-0 grid place-items-center rounded-sm border border-subtle bg-card text-secondary hover:border-strong hover:text-primary transition-colors"
            @click="fileInputEl?.click()"
          >
            <ImagePlus class="size-[17px]" aria-hidden="true" />
          </button>

          <textarea
            ref="textareaEl"
            v-model="draft"
            rows="1"
            aria-label="输入游戏问题"
            placeholder="输入游戏问题"
            class="min-h-11 md:min-h-9 max-h-[144px] flex-1 min-w-0 resize-none bg-transparent px-1.5 py-2.5 md:py-2 text-base md:text-sm leading-snug text-primary placeholder:text-muted outline-none"
            :class="textareaOverflow ? 'overflow-y-auto' : 'overflow-y-hidden'"
            @input="resizeTextarea"
            @keydown="onTextareaKeydown"
            @paste="onPaste"
          />

          <button
            v-if="chat.isStreaming"
            type="button"
            class="gp-pressable h-11 md:h-9 shrink-0 rounded-sm border border-danger/40 bg-danger/15 px-3.5 text-[13px] font-semibold text-danger hover:bg-danger/25 inline-flex items-center gap-1.5 whitespace-nowrap"
            @click="chat.stopStreaming()"
          >
            <Square class="size-3.5 fill-current" aria-hidden="true" />
            <span>停止生成</span>
          </button>

          <button
            v-else
            type="button"
            class="gp-pressable h-11 md:h-9 shrink-0 rounded-sm bg-accent px-4 text-[13px] font-bold text-on-accent hover:bg-accent-hover inline-flex items-center gap-1.5 whitespace-nowrap"
            @click="submitPrompt"
          >
            <span>发送<span class="hidden sm:inline">提问</span></span>
            <Send class="size-3.5" aria-hidden="true" />
          </button>
        </div>
      </div>
    </div>
  </section>
</template>
