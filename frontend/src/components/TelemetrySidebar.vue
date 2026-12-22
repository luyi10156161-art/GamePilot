<script setup lang="ts">
import { X } from 'lucide-vue-next'
import PlayerProfileSection from './PlayerProfileSection.vue'
import AgentTraceSection from './AgentTraceSection.vue'

const emit = defineEmits<{
  closeMobileDrawer: []
}>()
</script>

<template>
  <aside
    class="gp-scroll w-[316px] shrink-0 bg-panel border-l border-subtle flex flex-col h-full overflow-y-auto"
    aria-label="玩家配置与智能体协作链路"
  >
    <div class="lg:hidden flex items-center justify-between px-4 py-2.5 border-b border-subtle">
      <span class="text-xs font-semibold text-secondary">玩家档案与 A2A 轨迹</span>
      <button
        type="button"
        aria-label="关闭档案与轨迹面板"
        class="size-9 sm:size-7 grid place-items-center rounded-xs text-muted hover:text-primary"
        @click="emit('closeMobileDrawer')"
      >
        <X class="size-4" aria-hidden="true" />
      </button>
    </div>

    <PlayerProfileSection />
    <AgentTraceSection />
  </aside>
</template>
