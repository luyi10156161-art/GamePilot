<script setup lang="ts">
import { onMounted, onBeforeUnmount, reactive, ref, watch } from 'vue'
import type { AppViewTab, ChatSession } from '@/types/api'
import { useAuthStore } from '@/stores/auth'
import { useChatStore } from '@/stores/chat'
import { useProfileStore } from '@/stores/profile'
import { useStorefrontStore } from '@/stores/storefront'
import { useToastStore } from '@/stores/toast'

import LoginLauncher from './components/LoginLauncher.vue'
import TopNavBar from './components/TopNavBar.vue'
import HistorySidebar from './components/HistorySidebar.vue'
import TelemetrySidebar from './components/TelemetrySidebar.vue'
import ChatWorkspace from './components/ChatWorkspace.vue'
import StorefrontView from './components/StorefrontView.vue'
import OrdersView from './components/OrdersView.vue'
import OrderDialog from './components/OrderDialog.vue'
import ConfirmDialog from './components/ConfirmDialog.vue'
import ImageLightbox from './components/ImageLightbox.vue'
import ToastHost from './components/ToastHost.vue'

const auth = useAuthStore()
const chat = useChatStore()
const profile = useProfileStore()
const storefront = useStorefrontStore()
const toast = useToastStore()

const activeTab = ref<AppViewTab>('chat')

watch(activeTab, (nextTab) => {
  toast.clearTransientForScope(nextTab)
})

// Desktop (>= 1024px) collapsible sidebars vs Wide Desktop (>= 1280px) vs Mobile/Tablet drawers
const isDesktop = ref(typeof window !== 'undefined' ? window.innerWidth >= 1024 : true)
const isWideDesktop = ref(typeof window !== 'undefined' ? window.innerWidth >= 1280 : true)
const leftOpen = ref(typeof window !== 'undefined' ? window.innerWidth >= 1280 : true)
const rightOpen = ref(typeof window !== 'undefined' ? window.innerWidth >= 1024 : false)

const lightbox = reactive({ src: '', alt: '' })

const confirmState = reactive<{
  open: boolean
  title: string
  description: string
  confirmLabel: string
  destructive: boolean
  onConfirm: (() => void) | null
}>({
  open: false,
  title: '',
  description: '',
  confirmLabel: '确认',
  destructive: true,
  onConfirm: null,
})

function handleResize() {
  const w = window.innerWidth
  const nextDesktop = w >= 1024
  const nextWide = w >= 1280
  if (nextDesktop !== isDesktop.value || nextWide !== isWideDesktop.value) {
    isDesktop.value = nextDesktop
    isWideDesktop.value = nextWide
    if (!nextDesktop) {
      leftOpen.value = false
      rightOpen.value = false
    } else if (nextWide) {
      leftOpen.value = true
      rightOpen.value = true
    } else {
      leftOpen.value = false
      rightOpen.value = true
    }
  }
}

async function bootstrapWorkspace() {
  if (!auth.isAuthenticated) return
  await Promise.all([
    profile.fetchProfile(),
    chat.loadSessions(true),
    storefront.fetchProducts(),
    storefront.fetchOrders(),
  ])
}

watch(
  () => auth.isAuthenticated,
  (logged) => {
    if (logged) {
      toast.clearTransientForScope(activeTab.value)
      bootstrapWorkspace()
    } else {
      chat.resetLocal()
      profile.resetLocal()
      storefront.resetLocal()
      activeTab.value = 'chat'
    }
  },
)

onMounted(() => {
  window.addEventListener('resize', handleResize)
  if (auth.isAuthenticated) {
    bootstrapWorkspace()
  }
})

onBeforeUnmount(() => {
  window.removeEventListener('resize', handleResize)
})

function toggleLeft() {
  if (!isDesktop.value && !leftOpen.value) rightOpen.value = false
  leftOpen.value = !leftOpen.value
}

function toggleRight() {
  if (!isDesktop.value && !rightOpen.value) leftOpen.value = false
  rightOpen.value = !rightOpen.value
}

function askDeleteSession(session: ChatSession) {
  confirmState.open = true
  confirmState.title = '删除历史会话'
  confirmState.description = `确定要删除会话「${session.title}」吗？该会话下的对话消息将被移除，但你的跨会话玩家画像配置会继续保留。`
  confirmState.confirmLabel = '确认删除'
  confirmState.destructive = true
  confirmState.onConfirm = () => {
    chat.deleteSession(session.id)
  }
}

function askClearCurrentChat() {
  confirmState.open = true
  confirmState.title = '清空当前会话'
  confirmState.description = '确定要清空当前会话内的对话消息吗？你的长期玩家硬件与偏好画像不会被删除。'
  confirmState.confirmLabel = '清空会话'
  confirmState.destructive = true
  confirmState.onConfirm = () => {
    chat.clearCurrentSession()
  }
}

function askResetAllMemory() {
  confirmState.open = true
  confirmState.title = '重置全部记忆'
  confirmState.description = '该操作将清空所有历史对话会话以及长期保存的显卡配置与玩家画像，删除后无法恢复。是否继续？'
  confirmState.confirmLabel = '重置全部记忆'
  confirmState.destructive = true
  confirmState.onConfirm = () => {
    chat.resetAllMemory()
  }
}

function runConfirmedAction() {
  const fn = confirmState.onConfirm
  confirmState.open = false
  confirmState.onConfirm = null
  if (fn) fn()
}
</script>

<template>
  <a href="#main-workspace" class="gp-skip-link">跳转到主工作区</a>

  <!-- Unauthenticated Launcher View -->
  <LoginLauncher v-if="!auth.isAuthenticated" />

  <!-- Authenticated Platform Shell -->
  <div v-else class="h-dvh w-full flex flex-col overflow-hidden bg-canvas text-primary">
    <TopNavBar
      v-model:active-tab="activeTab"
      :username="auth.username"
      :order-count="storefront.orders.length"
      @logout="auth.logout(true)"
    />

    <!-- Collapsible 3-Column Shell (Store & Orders automatically take spacious full width) -->
    <div class="relative flex-1 min-h-0 min-w-0 flex overflow-hidden">
      <!-- Mobile/Tablet Backdrop when a drawer is open -->
      <div
        v-if="!isDesktop && activeTab === 'chat' && (leftOpen || rightOpen)"
        class="fixed inset-0 top-[96px] md:top-[56px] z-20 bg-[#06090e]/80 backdrop-blur-[2px]"
        aria-hidden="true"
        @click="leftOpen = false; rightOpen = false"
      />

      <!-- Column 1 (Left): Chat History Sidebar -->
      <div
        v-show="activeTab === 'chat' && leftOpen"
        :class="
          isDesktop
            ? 'h-full shrink-0'
            : 'fixed top-[96px] md:top-[56px] bottom-0 left-0 z-30 shadow-2xl'
        "
      >
        <HistorySidebar
          @request-delete-session="askDeleteSession"
          @request-reset-all="askResetAllMemory"
          @close-mobile-drawer="leftOpen = false"
        />
      </div>

      <!-- Column 2 (Center): Main Workspace (v-show preserves live SSE stream & scroll across views) -->
      <main id="main-workspace" class="relative flex-1 min-w-0 flex flex-col overflow-hidden">
        <ToastHost v-if="activeTab !== 'chat'" :scope="activeTab" />

        <ChatWorkspace
          v-show="activeTab === 'chat'"
          :left-open="leftOpen"
          :right-open="rightOpen"
          @toggle-left="toggleLeft"
          @toggle-right="toggleRight"
          @buy-product="storefront.openPurchaseDialog($event)"
          @open-store="activeTab = 'store'"
          @preview-image="(src, alt) => { lightbox.src = src; lightbox.alt = alt }"
          @request-clear-chat="askClearCurrentChat"
        >
          <template #toast>
            <ToastHost v-if="activeTab === 'chat'" scope="chat" />
          </template>
        </ChatWorkspace>

        <StorefrontView
          v-show="activeTab === 'store'"
          @buy-product="storefront.openPurchaseDialog($event)"
        />

        <OrdersView
          v-show="activeTab === 'orders'"
          @open-store="activeTab = 'store'"
        />
      </main>

      <!-- Column 3 (Right): Player Profile + A2A Live Collaboration Trace -->
      <div
        v-show="activeTab === 'chat' && rightOpen"
        :class="
          isDesktop
            ? 'h-full shrink-0'
            : 'fixed top-[96px] md:top-[56px] bottom-0 right-0 z-30 shadow-2xl'
        "
      >
        <TelemetrySidebar @close-mobile-drawer="rightOpen = false" />
      </div>
    </div>

    <!-- Accessible Native Dialogs -->
    <OrderDialog @view-orders="activeTab = 'orders'" />

    <ConfirmDialog
      :open="confirmState.open"
      :title="confirmState.title"
      :description="confirmState.description"
      :confirm-label="confirmState.confirmLabel"
      :destructive="confirmState.destructive"
      @close="confirmState.open = false"
      @confirm="runConfirmedAction"
    />

    <ImageLightbox
      :src="lightbox.src"
      :alt="lightbox.alt"
      @close="lightbox.src = ''"
    />
  </div>
</template>
