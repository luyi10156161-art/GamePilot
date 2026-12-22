<script setup lang="ts">
import { onMounted, onBeforeUnmount, ref, useId } from 'vue'
import { Check, Palette } from 'lucide-vue-next'
import icon from '../../public/favicon.svg?raw'

const themes = [
  { id: 'blue', name: '经典蓝', colors: ['#1a9fff', '#beee11'] },
  { id: 'violet', name: '霓虹紫 + 玫红', colors: ['#7c3aed', '#f43f5e'] },
  { id: 'nocturne', name: '夜幕紫 + 信号青 + 热粉', colors: ['#8b5cf6', '#22d3ee', '#ff3d7f'] },
  { id: 'venom', name: '毒液绿 + 黑', colors: ['#44d62c', '#ffffff'] },
  { id: 'cyber', name: '赛博青 + 品红', colors: ['#00e5ff', '#ff2e88'] },
] as const

const panelId = useId()
const open = ref(false)
const root = ref<HTMLElement>()
const trigger = ref<HTMLButtonElement>()
const current = ref(themes.find(t => t.id === document.documentElement.dataset.theme) ?? themes[1])

function applyTheme(theme: typeof themes[number]) {
  current.value = theme
  document.documentElement.dataset.theme = theme.id
  const styles = getComputedStyle(document.documentElement)
  const color = (key: string) => styles.getPropertyValue('--color-' + key).trim()
  document.querySelector('meta[name="theme-color"]')?.setAttribute('content', color('canvas'))
  const favicon = icon.replace('#1e1c35', color('card')).replace('#a78bfa', color('link')).replace('#f43f5e', color('highlight'))
  document.querySelector('link[rel="icon"]')?.setAttribute('href', 'data:image/svg+xml,' + encodeURIComponent(favicon))
}

function close() {
  open.value = false
  trigger.value?.focus()
}

function choose(theme: typeof themes[number]) {
  applyTheme(theme)
  try {
    localStorage.setItem('gp_theme', theme.id)
  } catch { /* The selection still applies for this page. */ }
  close()
}

function dismiss(event: Event) {
  if (!root.value?.contains(event.target as Node)) open.value = false
}

onMounted(() => {
  applyTheme(current.value)
  document.addEventListener('pointerdown', dismiss)
  document.addEventListener('focusin', dismiss)
})
onBeforeUnmount(() => {
  document.removeEventListener('pointerdown', dismiss)
  document.removeEventListener('focusin', dismiss)
})
</script>

<template>
  <div ref="root" @keydown.esc="close">
    <button
      ref="trigger" type="button" :aria-expanded="open" :aria-controls="panelId"
      :aria-label="'切换主题，当前为' + current.name" title="切换主题"
      class="flex h-10 sm:h-9 items-center justify-center gap-1.5 rounded-sm border border-edge bg-inset px-2.5 text-link hover:bg-elevated hover:border-link"
      @click="open = !open"
    >
      <Palette class="size-4.5" aria-hidden="true" />
      <span class="hidden xl:inline text-[13px] text-primary">主题</span>
    </button>
    <div
      v-if="open" :id="panelId" role="group" aria-label="界面主题"
      class="absolute right-0 top-full mt-2 z-40 w-64 max-w-[calc(100vw-2rem)] rounded-lg border border-strong bg-card p-1.5 shadow-xl"
    >
      <p class="px-3 py-2 text-xs text-muted">界面主题</p>
      <button
        v-for="theme in themes" :key="theme.id" type="button" :aria-pressed="theme.id === current.id"
        class="flex items-center gap-3 w-full h-11 rounded-sm px-3 text-[13px] whitespace-nowrap text-primary hover:bg-elevated aria-pressed:bg-selected"
        @click="choose(theme)"
      >
        <span class="flex -space-x-1" aria-hidden="true">
          <span v-for="color in theme.colors" :key="color" class="size-3.5 rounded-full ring-1 ring-card" :style="{ backgroundColor: color }" />
        </span>
        {{ theme.name }}
        <Check v-if="theme.id === current.id" class="ml-auto size-4 text-link" aria-hidden="true" />
      </button>
    </div>
  </div>
</template>
