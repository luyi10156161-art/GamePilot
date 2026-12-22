<script setup lang="ts">
import { computed, ref } from 'vue'
import { Activity, AlertCircle, Check, Copy, Image as ImageIcon, Loader2 } from 'lucide-vue-next'
import type { ChatMessage, Product } from '@/types/api'
import { renderSafeMarkdown } from '@/utils/markdown'
import ProductCard from './ProductCard.vue'

const props = defineProps<{
  message: ChatMessage
  isInspected?: boolean
}>()

const emit = defineEmits<{
  buyProduct: [product: Product]
  openStore: []
  previewImage: [src: string, alt: string]
  inspectTraces: [message: ChatMessage]
}>()

const copied = ref(false)

const safeHtml = computed(() => renderSafeMarkdown(props.message.content))

const agentBadges = computed(() => {
  const traces = props.message.meta?.traces || []
  const badges: { label: string; colorClass: string }[] = []
  const seen = new Set<string>()

  for (const t of traces) {
    const s = t.step.toLowerCase()
    if ((s.includes('视觉') || s.includes('vl')) && !seen.has('vl')) {
      seen.add('vl')
      badges.push({ label: 'VL 视觉解析', colorClass: 'text-agent-vision' })
    } else if ((s.includes('market') || s.includes('行情')) && !seen.has('mkt')) {
      seen.add('mkt')
      badges.push({ label: '行情硬件', colorClass: 'text-agent-market' })
    } else if ((s.includes('guide') || s.includes('攻略')) && !seen.has('gd')) {
      seen.add('gd')
      badges.push({ label: 'ES 混合 RAG', colorClass: 'text-agent-guide' })
    } else if ((s.includes('commerce') || s.includes('商城')) && !seen.has('cm')) {
      seen.add('cm')
      badges.push({ label: '自营商城', colorClass: 'text-agent-commerce' })
    }
  }
  return badges
})

const shortTime = computed(() => {
  const raw = props.message.created_at || ''
  if (raw.length >= 16) return raw.slice(11, 16)
  return raw
})

async function copyContent() {
  if (!props.message.content) return
  try {
    await navigator.clipboard.writeText(props.message.content)
    copied.value = true
    window.setTimeout(() => {
      copied.value = false
    }, 1600)
  } catch {
    // ignore clipboard denial
  }
}
</script>

<template>
  <!-- User Message -->
  <div
    v-if="message.role === 'user'"
    class="self-end max-w-[92%] sm:max-w-[82%] rounded-md border border-link/30 bg-selected px-3.5 py-2.5 text-sm leading-relaxed text-primary"
  >
    <!-- Live local screenshot thumbnail -->
    <button
      v-if="message.localImagePreview"
      type="button"
      class="mb-2 block overflow-hidden rounded-sm border border-subtle bg-inset max-w-[260px]"
      aria-label="放大查看上传的游戏截图"
      @click="emit('previewImage', message.localImagePreview, message.meta?.image_name || '游戏截图')"
    >
      <img
        :src="message.localImagePreview"
        :alt="message.meta?.image_name || '上传的游戏截图'"
        class="max-h-40 w-auto object-contain block"
      />
    </button>

    <!-- Historical reloaded attachment tag (lightweight metadata, no huge base64 in MySQL) -->
    <div
      v-else-if="message.meta?.has_image"
      class="mb-1.5 inline-flex items-center gap-1.5 rounded-xs border border-subtle bg-inset px-2 py-1 text-xs text-agent-vision"
    >
      <ImageIcon class="size-3.5 shrink-0" aria-hidden="true" />
      <span class="truncate max-w-[220px]">已附游戏截图：{{ message.meta.image_name || 'screenshot' }}</span>
    </div>

    <div class="whitespace-pre-wrap break-words">{{ message.content }}</div>

    <div v-if="shortTime" class="mt-1 flex justify-end text-xs text-muted tabular-nums">
      <span>{{ shortTime }}</span>
    </div>
  </div>

  <!-- Assistant Editorial Card -->
  <article
    v-else
    class="gp-card-surface rounded-md overflow-hidden min-w-0"
  >
    <header class="flex flex-wrap items-center justify-between gap-2 border-b border-subtle bg-inset/50 px-4 py-2">
      <div class="flex flex-wrap items-center gap-2">
        <span class="text-[13px] font-semibold text-primary">GamePilot 领航回复</span>
        <span
          v-for="b in agentBadges"
          :key="b.label"
          class="rounded-xs border border-subtle bg-inset px-1.5 py-0.5 text-xs font-medium leading-none whitespace-nowrap"
          :class="b.colorClass"
        >
          {{ b.label }}
        </span>
      </div>

      <div class="flex items-center gap-1.5">
        <button
          v-if="message.meta?.traces?.length"
          type="button"
          class="inline-flex items-center gap-1 rounded-xs px-2.5 py-1.5 sm:px-2 sm:py-1 text-xs transition-colors"
          :class="isInspected ? 'text-link bg-link/10' : 'text-muted hover:text-primary hover:bg-white/[0.04]'"
          @click="emit('inspectTraces', message)"
        >
          <Activity class="size-3" aria-hidden="true" />
          <span>轨迹</span>
        </button>

        <button
          v-if="message.content"
          type="button"
          aria-label="复制本条回复内容"
          class="inline-flex items-center gap-1 rounded-xs px-2.5 py-1.5 sm:px-2 sm:py-1 text-xs text-muted hover:text-primary hover:bg-white/[0.04] transition-colors"
          @click="copyContent"
        >
          <Check v-if="copied" class="size-3.5 text-ok" aria-hidden="true" />
          <Copy v-else class="size-3.5" aria-hidden="true" />
          <span>{{ copied ? '已复制' : '复制' }}</span>
        </button>
      </div>
    </header>

    <div class="px-4 py-3.5">
      <!-- Waiting for first token -->
      <div
        v-if="message.streaming && !message.content"
        role="status"
        aria-live="polite"
        class="flex items-center gap-2.5 py-2 text-[13.5px] text-secondary"
      >
        <Loader2 class="size-4 animate-spin text-accent shrink-0" aria-hidden="true" />
        <span>正在调度 A2A 智能体与检索知识库，右侧面板可查看实时节点进度...</span>
      </div>

      <!-- Rendered Markdown Body -->
      <div
        v-if="message.content"
        class="gp-prose"
        v-html="safeHtml"
      />

      <!-- Error Banner -->
      <div
        v-if="message.errorText"
        role="alert"
        class="mt-2 flex items-start gap-2 rounded-sm border border-danger/35 bg-danger/10 px-3 py-2.5 text-xs text-danger"
      >
        <AlertCircle class="size-4 shrink-0 mt-0.5" aria-hidden="true" />
        <span>{{ message.errorText }}</span>
      </div>

      <!-- Embedded Horizontal Steam Product Cards -->
      <div
        v-if="message.meta?.cards?.length"
        class="mt-3.5 border-t border-subtle pt-3 flex flex-col gap-2"
      >
        <div class="flex items-center justify-between text-xs font-semibold text-muted">
          <span>匹配的自营优惠商品（{{ message.meta.cards.length }}）</span>
          <button
            type="button"
            class="rounded-xs px-2.5 py-1.5 sm:px-2 sm:py-0.5 font-medium text-link hover:bg-link/10"
            @click="emit('openStore')"
          >
            进入自营商城
          </button>
        </div>

        <ProductCard
          v-for="prod in message.meta.cards"
          :key="prod.id"
          :product="prod"
          variant="compact"
          @buy="emit('buyProduct', $event)"
        />
      </div>
    </div>
  </article>
</template>
