<script setup lang="ts">
import { computed } from 'vue'
import { Activity, Loader2 } from 'lucide-vue-next'
import { useChatStore } from '@/stores/chat'
import { detectTraceNodeColor, friendlyTraceTitle } from '@/utils/gameArtwork'

const chat = useChatStore()

const maxElapsed = computed(() => {
  const vals = chat.activeTraces.map((t) => Number(t.elapsed || 0))
  return Math.max(0.5, ...vals)
})

const isPlannerMode = computed(() => chat.currentRouteMode.includes('Planner'))

function barPercent(elapsed: number): string {
  const pct = Math.min(100, Math.max(12, Math.round((elapsed / maxElapsed.value) * 100)))
  return `${pct}%`
}
</script>

<template>
  <section class="flex-1 px-4 py-3.5">
    <div class="flex items-center justify-between gap-2 mb-2.5">
      <h2 class="text-[13px] font-semibold text-primary flex items-center gap-1.5 m-0">
        <Activity class="size-4 text-muted shrink-0" aria-hidden="true" />
        <span>A2A 实时协作链路</span>
      </h2>
      <span class="font-mono text-xs text-muted tabular-nums">
        {{ chat.activeTraces.length }} 节点
      </span>
    </div>

    <!-- Route Channel Summary Strip -->
    <div
      v-if="chat.activeTraces.length > 0 || chat.isStreaming"
      class="mb-3 flex items-center justify-between gap-2 rounded-sm border border-subtle bg-inset px-2.5 py-2"
    >
      <span
        class="inline-flex items-center gap-1.5 text-xs font-semibold truncate"
        :class="isPlannerMode ? 'text-gold' : 'text-link'"
      >
        <Loader2 v-if="chat.isStreaming" class="size-3.5 animate-spin shrink-0" aria-hidden="true" />
        <span v-else class="size-1.5 rounded-full bg-highlight shrink-0" aria-hidden="true" />
        <span class="truncate">{{ chat.currentRouteMode || '正在识别意图与路由...' }}</span>
      </span>

      <span class="font-mono text-xs text-muted tabular-nums shrink-0">
        {{ chat.totalElapsed.toFixed(2) }}s
      </span>
    </div>

    <!-- Empty Trace Hint -->
    <div
      v-if="chat.activeTraces.length === 0 && !chat.isStreaming"
      class="rounded-sm border border-subtle bg-inset px-3 py-3 text-xs text-muted leading-relaxed"
    >
      提问后，你可以在这里查看哪些助手正在协作、任务是并行还是分步执行，以及每一步用了多久。
    </div>

    <!-- Vertical Rail Timeline -->
    <div v-else class="relative flex flex-col gap-2 pl-3.5">
      <div
        class="absolute left-[3px] top-1.5 bottom-1.5 w-px bg-edge"
        aria-hidden="true"
      />

      <div
        v-for="(node, idx) in chat.activeTraces"
        :key="`${node.step}-${idx}`"
        class="relative rounded-sm border border-subtle bg-inset px-2.5 py-2"
      >
        <span
          class="absolute -left-[15px] top-3 size-[7px] rounded-full border-2 border-panel"
          :style="{ backgroundColor: detectTraceNodeColor(node.step) }"
          aria-hidden="true"
        />

        <div class="flex items-center justify-between gap-2 mb-0.5">
          <span class="text-[12.5px] font-semibold text-primary truncate" :title="node.step">
            {{ friendlyTraceTitle(node.step) }}
          </span>
          <span class="font-mono text-xs text-secondary tabular-nums shrink-0">
            {{ Number(node.elapsed).toFixed(2) }}s
          </span>
        </div>

        <p class="m-0 text-xs text-muted leading-snug break-words">
          {{ node.detail }}
        </p>

        <div class="mt-1.5 h-[3px] w-full overflow-hidden rounded-[1px] bg-subtle">
          <div
            class="h-full"
            :style="{
              width: barPercent(node.elapsed),
              backgroundColor: detectTraceNodeColor(node.step),
            }"
          />
        </div>
      </div>

      <!-- In-flight Waiting Node -->
      <div
        v-if="chat.isStreaming"
        class="relative rounded-sm border border-accent/35 bg-inset px-2.5 py-2 text-xs text-secondary flex items-center gap-2"
      >
        <Loader2 class="size-3.5 animate-spin text-accent shrink-0" aria-hidden="true" />
        <span>正在汇总多智能体证据并流式生成回复...</span>
      </div>
    </div>
  </section>
</template>
