<script setup lang="ts">
import { computed } from 'vue'
import { AlertCircle, CheckCircle2, Info, X } from 'lucide-vue-next'
import { useToastStore } from '@/stores/toast'
import type { ToastScope } from '@/types/api'

const props = defineProps<{
  scope: ToastScope
}>()

const toast = useToastStore()

const visibleItems = computed(() =>
  toast.items.filter(
    (item) => item.tone === 'error' || item.scope === 'global' || item.scope === props.scope,
  ),
)
</script>

<template>
  <div
    aria-live="polite"
    aria-atomic="false"
    class="pointer-events-none absolute top-2.5 left-1/2 -translate-x-1/2 z-40 flex flex-col items-center gap-2 w-max max-w-[calc(100%-24px)]"
  >
    <div
      v-for="item in visibleItems"
      :key="item.id"
      :role="item.tone === 'error' ? 'alert' : 'status'"
      class="pointer-events-none flex items-center justify-between gap-2 rounded-md border bg-card/95 backdrop-blur-xs pl-3 pr-1.5 py-1.5 text-[13px] text-primary shadow-xl max-w-full"
      :class="
        item.tone === 'error'
          ? 'border-danger/45'
          : item.tone === 'success'
            ? 'border-ok/40'
            : 'border-strong'
      "
    >
      <div class="pointer-events-none flex items-center gap-2 min-w-0">
        <AlertCircle v-if="item.tone === 'error'" class="size-4 text-danger shrink-0" aria-hidden="true" />
        <CheckCircle2 v-else-if="item.tone === 'success'" class="size-4 text-ok shrink-0" aria-hidden="true" />
        <Info v-else class="size-4 text-link shrink-0" aria-hidden="true" />
        <span class="break-words">{{ item.message }}</span>
      </div>

      <button
        type="button"
        aria-label="关闭通知"
        class="pointer-events-auto size-7 shrink-0 grid place-items-center rounded-xs text-muted hover:text-primary hover:bg-elevated/80 transition-colors"
        @click.stop="toast.dismiss(item.id)"
      >
        <X class="size-3.5" aria-hidden="true" />
      </button>
    </div>
  </div>
</template>
