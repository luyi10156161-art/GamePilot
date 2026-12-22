<script setup lang="ts">
import { ref } from 'vue'
import { AlertCircle, Check, Copy, ShoppingBag } from 'lucide-vue-next'
import { useStorefrontStore } from '@/stores/storefront'
import { segmentProductTitle } from '@/utils/gameArtwork'
import GameCoverArt from './GameCoverArt.vue'

const emit = defineEmits<{
  openStore: []
}>()

const store = useStorefrontStore()
const copiedOrderNo = ref('')

async function copyOrderNo(orderNo: string) {
  try {
    await navigator.clipboard.writeText(orderNo)
    copiedOrderNo.value = orderNo
    window.setTimeout(() => {
      if (copiedOrderNo.value === orderNo) copiedOrderNo.value = ''
    }, 1600)
  } catch {
    // ignore
  }
}
</script>

<template>
  <section class="gp-scroll flex-1 overflow-y-auto px-4 sm:px-7 py-6">
    <div class="max-w-[960px] mx-auto">
      <div class="flex flex-wrap items-end justify-between gap-4 mb-5">
        <div>
          <h1 class="text-xl font-semibold tracking-tight text-primary m-0 mb-1">
            我的模拟订单
          </h1>
          <p class="m-0 text-[13px] text-muted">
            在这里查看购买记录，复制订单号核对详情。
          </p>
        </div>

        <div class="flex items-center gap-5 text-[13px] text-muted tabular-nums">
          <span>
            订单数 <strong class="ml-1 text-[15px] text-primary">{{ store.orders.length }}</strong>
          </span>
          <span>
            累计实付
            <strong class="ml-1 text-[15px] text-discount-fg">
              ¥{{ store.totalSpent.toFixed(2) }}
            </strong>
          </span>
        </div>
      </div>

      <!-- Error State -->
      <div
        v-if="store.errorOrders"
        role="alert"
        class="rounded-md border border-danger/35 bg-danger/10 p-5 flex items-center justify-between gap-4"
      >
        <div class="flex items-center gap-2.5 text-sm text-danger">
          <AlertCircle class="size-4 shrink-0" aria-hidden="true" />
          <span>{{ store.errorOrders }}</span>
        </div>
        <button
          type="button"
          class="h-8 rounded-sm border border-edge bg-card px-3 text-xs font-medium text-primary hover:bg-elevated"
          @click="store.fetchOrders()"
        >
          重试加载
        </button>
      </div>

      <!-- Loading Skeleton -->
      <div
        v-else-if="store.loadingOrders"
        role="status"
        aria-busy="true"
        aria-label="正在加载订单记录"
        class="flex flex-col gap-2.5"
      >
        <div v-for="n in 3" :key="n" class="gp-skeleton h-20 rounded-md" />
      </div>

      <!-- Empty State -->
      <div
        v-else-if="store.orders.length === 0"
        class="gp-card-surface rounded-md py-14 px-6 text-center"
      >
        <p class="m-0 mb-3 text-sm text-secondary">
          还没有模拟订单。你可以从商城或对话中的推荐卡片下单。
        </p>
        <button
          type="button"
          class="gp-pressable h-10 sm:h-9 rounded-sm bg-accent px-4 text-xs font-bold text-on-accent hover:bg-accent-hover inline-flex items-center gap-1.5"
          @click="emit('openStore')"
        >
          <ShoppingBag class="size-3.5" aria-hidden="true" />
          <span>浏览自营商城</span>
        </button>
      </div>

      <!-- Orders List -->
      <div v-else class="flex flex-col gap-2.5">
        <article
          v-for="ord in store.orders"
          :key="ord.order_no"
          class="gp-card-surface grid grid-cols-1 sm:grid-cols-[108px_1fr_auto] items-center gap-3.5 sm:gap-4 rounded-md px-4 py-3.5 sm:py-3"
        >
          <div class="hidden sm:block h-[60px] w-[108px] overflow-hidden rounded-sm border border-subtle">
            <GameCoverArt
              :game-hint="`${ord.game_tag || ''} ${ord.product_title}`"
              :category="ord.category"
              :sku="ord.sku"
            />
          </div>

          <div class="min-w-0">
            <div class="mb-1.5 sm:mb-1 flex flex-wrap items-center gap-2">
              <span class="rounded-xs border border-ok/25 bg-ok/10 px-2 py-0.5 text-xs font-semibold text-ok">
                已支付 模拟发码
              </span>
              <span class="font-mono text-xs text-muted tabular-nums">
                {{ ord.order_no }}
              </span>
              <button
                type="button"
                class="inline-flex items-center gap-1 rounded-xs px-2 py-1.5 sm:px-1.5 sm:py-0.5 text-xs text-link hover:bg-link/10"
                @click="copyOrderNo(ord.order_no)"
              >
                <Check v-if="copiedOrderNo === ord.order_no" class="size-3 text-ok" aria-hidden="true" />
                <Copy v-else class="size-3" aria-hidden="true" />
                <span>{{ copiedOrderNo === ord.order_no ? '已复制' : '复制单号' }}</span>
              </button>
            </div>

            <h3 class="m-0 mb-1 sm:mb-0.5 sm:truncate text-[15px] leading-snug font-semibold text-primary" :title="ord.product_title">
              <template v-for="(seg, idx) in segmentProductTitle(ord.product_title)" :key="idx">
                <span v-if="seg.trim()" class="inline-block whitespace-pre">{{ seg }}</span>
                <span v-else class="whitespace-pre">{{ seg }}</span>
              </template>
            </h3>

            <div class="text-xs text-muted tabular-nums">
              下单时间：{{ ord.created_at }}
            </div>
          </div>

          <div class="flex sm:flex-col items-baseline sm:items-end justify-between border-t sm:border-t-0 border-subtle pt-2 sm:pt-0 tabular-nums">
            <span class="text-xs text-muted">实付金额</span>
            <span class="text-lg font-bold text-primary">
              ¥{{ Number(ord.amount).toFixed(2) }}
            </span>
          </div>
        </article>
      </div>
    </div>
  </section>
</template>
