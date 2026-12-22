<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { Check, CheckCircle2, Copy, Loader2, X } from 'lucide-vue-next'
import { useStorefrontStore } from '@/stores/storefront'
import { useAuthStore } from '@/stores/auth'

const emit = defineEmits<{
  viewOrders: []
}>()

const store = useStorefrontStore()
const auth = useAuthStore()

const dialogEl = ref<HTMLDialogElement | null>(null)
const copied = ref(false)

const isOpen = computed(() => Boolean(store.pendingProduct))

const savings = computed(() => {
  const p = store.pendingProduct
  if (!p) return 0
  return Math.max(0, Number(p.original_price) - Number(p.sale_price))
})

watch(isOpen, (open) => {
  const dlg = dialogEl.value
  if (!dlg) return
  if (open && !dlg.open) {
    copied.value = false
    dlg.showModal()
  } else if (!open && dlg.open) {
    dlg.close()
  }
})

function handleClose() {
  store.closePurchaseDialog()
}

function onBackdropClick(e: MouseEvent) {
  if (e.target === dialogEl.value && !store.placingOrder) {
    handleClose()
  }
}

async function copyOrderNo() {
  const no = store.completedOrder?.order_no
  if (!no) return
  try {
    await navigator.clipboard.writeText(no)
    copied.value = true
    window.setTimeout(() => {
      copied.value = false
    }, 1600)
  } catch {
    // ignore
  }
}

function goOrders() {
  handleClose()
  emit('viewOrders')
}
</script>

<template>
  <dialog
    ref="dialogEl"
    aria-labelledby="gp-order-dialog-title"
    class="m-auto w-[calc(100%_-_2rem)] max-w-[440px] rounded-lg border border-strong bg-card p-0 text-primary shadow-2xl backdrop:bg-[#070a0f]/78 backdrop:backdrop-blur-xs"
    @close="handleClose"
    @click="onBackdropClick"
  >
    <div v-if="store.pendingProduct" class="flex flex-col">
      <header class="flex items-center justify-between border-b border-subtle bg-panel px-5 py-4">
        <h2 id="gp-order-dialog-title" class="m-0 text-base font-semibold text-primary">
          {{ store.completedOrder ? '模拟下单已完成' : '确认模拟下单' }}
        </h2>
        <button
          type="button"
          :disabled="store.placingOrder"
          aria-label="关闭弹窗"
          class="size-7 grid place-items-center rounded-xs text-muted hover:bg-elevated hover:text-primary"
          @click="handleClose"
        >
          <X class="size-4" aria-hidden="true" />
        </button>
      </header>

      <!-- Step 1: Order Confirmation -->
      <div v-if="!store.completedOrder" class="flex flex-col gap-3.5 px-5 py-4.5">
        <div class="text-sm font-semibold text-primary leading-snug">
          {{ store.pendingProduct.title }}
        </div>

        <div class="flex flex-col rounded-sm border border-subtle bg-inset px-3 py-1 tabular-nums text-[13px]">
          <div class="flex items-center justify-between border-b border-subtle py-2">
            <span class="text-muted">商品编码</span>
            <strong class="font-mono text-primary">{{ store.pendingProduct.sku }}</strong>
          </div>
          <div class="flex items-center justify-between border-b border-subtle py-2">
            <span class="text-muted">购买账号</span>
            <strong class="text-primary">{{ auth.username }}</strong>
          </div>
          <div class="flex items-center justify-between border-b border-subtle py-2">
            <span class="text-muted">参考原价</span>
            <span class="text-muted line-through">
              ¥{{ Number(store.pendingProduct.original_price).toFixed(2) }}
            </span>
          </div>
          <div v-if="savings > 0" class="flex items-center justify-between border-b border-subtle py-2">
            <span class="text-muted">平台直降</span>
            <strong class="text-discount-fg">-¥{{ savings.toFixed(2) }}</strong>
          </div>
          <div class="flex items-center justify-between py-2">
            <span class="text-muted">模拟实付</span>
            <strong class="text-[17px] text-primary">
              ¥{{ Number(store.pendingProduct.sale_price).toFixed(2) }}
            </strong>
          </div>
        </div>

        <div
          v-if="store.orderError"
          role="alert"
          class="rounded-sm border border-danger/35 bg-danger/10 px-3 py-2 text-xs text-danger"
        >
          {{ store.orderError }}
        </div>

        <p class="m-0 text-xs text-muted">
          模拟下单会扣减商品库存，不会产生真实扣款。
        </p>
      </div>

      <!-- Step 2: Receipt State -->
      <div v-else class="flex flex-col gap-3.5 px-5 py-5">
        <div class="flex items-center gap-2.5 text-ok">
          <CheckCircle2 class="size-5 shrink-0" aria-hidden="true" />
          <span class="text-sm font-semibold">模拟下单成功，商品库存已更新</span>
        </div>

        <div class="flex flex-col rounded-sm border border-subtle bg-inset px-3 py-1 tabular-nums text-[13px]">
          <div class="flex items-center justify-between border-b border-subtle py-2 gap-3">
            <span class="text-muted shrink-0 whitespace-nowrap">订单编号</span>
            <div class="inline-flex items-center gap-1.5 min-w-0">
              <strong class="font-mono text-primary truncate">{{ store.completedOrder.order_no }}</strong>
              <button
                type="button"
                class="inline-flex items-center gap-1 rounded-xs px-2 py-1 sm:px-1.5 sm:py-0.5 text-xs text-link hover:bg-link/10 shrink-0 whitespace-nowrap"
                @click="copyOrderNo"
              >
                <Check v-if="copied" class="size-3 text-ok" aria-hidden="true" />
                <Copy v-else class="size-3" aria-hidden="true" />
                <span>{{ copied ? '已复制' : '复制' }}</span>
              </button>
            </div>
          </div>
          <div class="flex items-center justify-between border-b border-subtle py-2 gap-3">
            <span class="text-muted shrink-0 whitespace-nowrap">商品名称</span>
            <span class="min-w-0 flex-1 text-right truncate text-primary">{{ store.completedOrder.product_title }}</span>
          </div>
          <div class="flex items-center justify-between py-2 gap-3">
            <span class="text-muted shrink-0 whitespace-nowrap">实付金额</span>
            <strong class="text-base text-discount-fg">
              ¥{{ Number(store.completedOrder.amount).toFixed(2) }}
            </strong>
          </div>
        </div>
      </div>

      <footer class="flex justify-end gap-2.5 border-t border-subtle bg-panel px-5 py-3.5">
        <template v-if="!store.completedOrder">
          <button
            type="button"
            :disabled="store.placingOrder"
            class="h-10 sm:h-9 rounded-sm border border-edge bg-card px-4 text-[13px] font-medium text-primary hover:bg-elevated"
            @click="handleClose"
          >
            取消
          </button>
          <button
            type="button"
            :disabled="store.placingOrder"
            class="gp-pressable h-10 sm:h-9 rounded-sm bg-buy-bg px-4 text-[13px] font-semibold text-on-buy hover:bg-buy-hover inline-flex items-center gap-1.5"
            @click="store.confirmPurchase()"
          >
            <Loader2 v-if="store.placingOrder" class="size-3.5 animate-spin" aria-hidden="true" />
            <span>{{ store.placingOrder ? '正在创建订单...' : '确认下单' }}</span>
          </button>
        </template>

        <template v-else>
          <button
            type="button"
            class="h-10 sm:h-9 rounded-sm border border-edge bg-card px-4 text-[13px] font-medium text-primary hover:bg-elevated"
            @click="handleClose"
          >
            返回继续浏览
          </button>
          <button
            type="button"
            class="gp-pressable h-10 sm:h-9 rounded-sm bg-accent px-4 text-[13px] font-bold text-on-accent hover:bg-accent-hover"
            @click="goOrders"
          >
            查看我的订单
          </button>
        </template>
      </footer>
    </div>
  </dialog>
</template>
