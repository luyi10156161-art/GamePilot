<script setup lang="ts">
import ThemePicker from './ThemePicker.vue'
import { ref, onMounted, onBeforeUnmount } from 'vue'
import { ChevronDown, FileText, LogOut, MessageSquare, ShoppingBag } from 'lucide-vue-next'
import type { AppViewTab } from '@/types/api'

defineProps<{
  activeTab: AppViewTab
  username: string
  orderCount: number
}>()

const emit = defineEmits<{
  'update:activeTab': [tab: AppViewTab]
  logout: []
}>()

const menuOpen = ref(false)
const menuRef = ref<HTMLElement | null>(null)

function onDocClick(e: MouseEvent) {
  if (menuRef.value && !menuRef.value.contains(e.target as Node)) {
    menuOpen.value = false
  }
}

onMounted(() => document.addEventListener('click', onDocClick))
onBeforeUnmount(() => document.removeEventListener('click', onDocClick))
</script>

<template>
  <header class="shrink-0 z-20 bg-panel border-b border-subtle">
    <!-- Primary Row -->
    <div class="h-[52px] md:h-[56px] px-3.5 md:px-5 flex items-center justify-between gap-4">
      <button
        type="button"
        class="min-h-9 flex items-center gap-2.5 min-w-0 text-left"
        @click="emit('update:activeTab', 'chat')"
      >
        <span class="size-7 rounded-sm border border-edge bg-elevated grid place-items-center shrink-0" aria-hidden="true">
          <svg width="17" height="17" viewBox="0 0 24 24" fill="none">
            <path d="M4 12L12 4L20 12L12 20L4 12Z" stroke="var(--color-link)" stroke-width="1.8" />
            <path d="M9 12L12 9L15 12L12 15L9 12Z" fill="var(--color-highlight)" />
          </svg>
        </span>
        <span class="text-[15px] font-bold tracking-tight text-primary whitespace-nowrap">
          GamePilot 游智领航
        </span>
        <span class="hidden lg:inline-block border-l border-edge pl-2.5 text-xs font-medium text-muted whitespace-nowrap">
          极光游戏盒子
        </span>
      </button>

      <!-- Desktop Navigation -->
      <nav class="hidden md:flex items-stretch h-[56px] gap-1" aria-label="主导航">
        <button
          type="button"
          :aria-current="activeTab === 'chat' ? 'page' : undefined"
          class="relative inline-flex items-center gap-2 px-4 text-sm font-medium whitespace-nowrap transition-colors"
          :class="activeTab === 'chat' ? 'text-primary font-semibold' : 'text-secondary hover:text-primary hover:bg-white/[0.03]'"
          @click="emit('update:activeTab', 'chat')"
        >
          <MessageSquare class="size-4" aria-hidden="true" />
          <span>智能领航</span>
          <span
            v-if="activeTab === 'chat'"
            class="absolute inset-x-3 bottom-0 h-0.5 bg-linear-to-r from-accent to-(--gp-tab-end)"
            aria-hidden="true"
          />
        </button>

        <button
          type="button"
          :aria-current="activeTab === 'store' ? 'page' : undefined"
          class="relative inline-flex items-center gap-2 px-4 text-sm font-medium whitespace-nowrap transition-colors"
          :class="activeTab === 'store' ? 'text-primary font-semibold' : 'text-secondary hover:text-primary hover:bg-white/[0.03]'"
          @click="emit('update:activeTab', 'store')"
        >
          <ShoppingBag class="size-4" aria-hidden="true" />
          <span>自营商城</span>
          <span
            v-if="activeTab === 'store'"
            class="absolute inset-x-3 bottom-0 h-0.5 bg-linear-to-r from-accent to-(--gp-tab-end)"
            aria-hidden="true"
          />
        </button>

        <button
          type="button"
          :aria-current="activeTab === 'orders' ? 'page' : undefined"
          class="relative inline-flex items-center gap-2 px-4 text-sm font-medium whitespace-nowrap transition-colors"
          :class="activeTab === 'orders' ? 'text-primary font-semibold' : 'text-secondary hover:text-primary hover:bg-white/[0.03]'"
          @click="emit('update:activeTab', 'orders')"
        >
          <FileText class="size-4" aria-hidden="true" />
          <span>我的订单</span>
          <span
            v-if="orderCount > 0"
            class="rounded-xs border border-highlight/25 bg-discount-bg px-1.5 py-0.5 text-xs leading-none text-discount-fg tabular-nums"
          >
            {{ orderCount }}
          </span>
          <span
            v-if="activeTab === 'orders'"
            class="absolute inset-x-3 bottom-0 h-0.5 bg-linear-to-r from-accent to-(--gp-tab-end)"
            aria-hidden="true"
          />
        </button>
      </nav>

      <div class="relative flex shrink-0 items-center gap-2">
        <ThemePicker />
        <!-- Account Dropdown -->
        <div ref="menuRef" class="relative shrink-0">
          <button
            type="button"
            :aria-expanded="menuOpen"
            aria-haspopup="menu"
            :aria-label="`当前登录账号 ${username}`"
            class="h-10 sm:h-9 inline-flex items-center gap-2 rounded-sm border border-subtle bg-inset pl-1.5 pr-2.5 text-[13px] font-medium text-primary hover:border-strong transition-colors"
            @click="menuOpen = !menuOpen"
          >
            <span class="size-6 rounded-xs border border-link/35 bg-selected text-xs font-bold text-link grid place-items-center uppercase">
              {{ (username || 'G').slice(0, 1) }}
            </span>
            <span class="hidden sm:inline md:hidden lg:inline max-w-[110px] truncate">{{ username }}</span>
            <ChevronDown class="size-3.5 text-muted" aria-hidden="true" />
          </button>

          <div
            v-if="menuOpen"
            role="menu"
            class="absolute right-0 mt-1.5 w-44 rounded-md border border-strong bg-card py-1 shadow-xl z-30"
          >
            <div class="px-3 py-2 border-b border-subtle text-xs text-muted">
              当前玩家：<strong class="text-primary">{{ username }}</strong>
            </div>
            <button
              type="button"
              role="menuitem"
              class="w-full px-3 py-2 text-left text-[13px] text-danger hover:bg-elevated inline-flex items-center gap-2"
              @click="menuOpen = false; emit('logout')"
            >
              <LogOut class="size-3.5" aria-hidden="true" />
              <span>退出当前账号</span>
            </button>
          </div>
        </div>
      </div>
    </div>

    <!-- Mobile Dedicated 44px 3-Tab Strip (<= 767px) -->
    <nav
      class="grid md:hidden grid-cols-3 h-11 border-t border-subtle bg-panel"
      aria-label="移动主导航"
    >
      <button
        type="button"
        :aria-current="activeTab === 'chat' ? 'page' : undefined"
        class="relative h-11 inline-flex items-center justify-center gap-1.5 text-[13px] font-medium"
        :class="activeTab === 'chat' ? 'text-primary font-semibold' : 'text-secondary'"
        @click="emit('update:activeTab', 'chat')"
      >
        <span>智能领航</span>
        <span v-if="activeTab === 'chat'" class="absolute inset-x-4 bottom-0 h-0.5 bg-linear-to-r from-accent to-(--gp-tab-end)" />
      </button>
      <button
        type="button"
        :aria-current="activeTab === 'store' ? 'page' : undefined"
        class="relative h-11 inline-flex items-center justify-center gap-1.5 text-[13px] font-medium"
        :class="activeTab === 'store' ? 'text-primary font-semibold' : 'text-secondary'"
        @click="emit('update:activeTab', 'store')"
      >
        <span>自营商城</span>
        <span v-if="activeTab === 'store'" class="absolute inset-x-4 bottom-0 h-0.5 bg-linear-to-r from-accent to-(--gp-tab-end)" />
      </button>
      <button
        type="button"
        :aria-current="activeTab === 'orders' ? 'page' : undefined"
        class="relative h-11 inline-flex items-center justify-center gap-1.5 text-[13px] font-medium"
        :class="activeTab === 'orders' ? 'text-primary font-semibold' : 'text-secondary'"
        @click="emit('update:activeTab', 'orders')"
      >
        <span>我的订单</span>
        <span
          v-if="orderCount > 0"
          class="rounded-xs bg-discount-bg text-discount-fg px-1.5 py-0.5 text-[11px] leading-none tabular-nums"
        >
          {{ orderCount }}
        </span>
        <span v-if="activeTab === 'orders'" class="absolute inset-x-4 bottom-0 h-0.5 bg-linear-to-r from-accent to-(--gp-tab-end)" />
      </button>
    </nav>
  </header>
</template>
