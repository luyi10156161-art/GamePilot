<script setup lang="ts">
import { onBeforeUnmount } from 'vue'
import { AlertCircle, RotateCcw, Search, X } from 'lucide-vue-next'
import { useStorefrontStore } from '@/stores/storefront'
import type { Product } from '@/types/api'
import ProductCard from './ProductCard.vue'

const emit = defineEmits<{
  buyProduct: [product: Product]
}>()

const store = useStorefrontStore()

const CATEGORIES = [
  { value: '', label: '全部商品' },
  { value: 'cdkey', label: '正版 CDKey' },
  { value: 'accelerator', label: '游戏加速器' },
  { value: 'peripheral', label: '动作外设' },
]

const GAME_FILTERS = [
  { value: '', label: '全部游戏' },
  { value: '黑神话', label: '黑神话：悟空' },
  { value: '影之刃', label: '影之刃' },
  { value: '云顶之弈', label: '云顶之弈' },
]

let searchTimer: number | undefined

function selectCategory(val: string) {
  store.categoryFilter = val
  store.fetchProducts()
}

function selectGame(val: string) {
  store.gameFilter = val
  store.fetchProducts()
}

function onSearchInput() {
  if (searchTimer) window.clearTimeout(searchTimer)
  searchTimer = window.setTimeout(() => {
    store.fetchProducts()
  }, 240)
}

function clearSearch() {
  if (searchTimer) window.clearTimeout(searchTimer)
  store.keyword = ''
  store.fetchProducts()
}

onBeforeUnmount(() => {
  if (searchTimer) window.clearTimeout(searchTimer)
})
</script>

<template>
  <section class="gp-scroll flex-1 overflow-y-auto px-4 sm:px-7 pt-2.5 pb-4 sm:py-6">
    <div class="max-w-[1120px] mx-auto">
      <div class="flex flex-wrap items-baseline justify-between gap-x-4 gap-y-1 mb-2.5 sm:mb-4">
        <div class="min-w-0">
          <h1 class="text-lg sm:text-xl font-semibold tracking-tight text-primary m-0 sm:mb-1">
            极光自营商城
          </h1>
          <p class="hidden sm:block m-0 text-[13px] text-muted">
            平台直供 Steam 正版 CDKey、云顶 PBE 专线加速器与动作游戏特调外设，模拟下单实时扣减库存。
          </p>
        </div>
        <span class="text-xs sm:text-[13px] text-muted tabular-nums shrink-0">
          在售 {{ store.products.length }} 件商品
        </span>
      </div>

      <!-- Filter & Search Bar -->
      <div class="mb-2.5 sm:mb-5 flex flex-col gap-1.5 sm:gap-2.5 rounded-md border border-subtle bg-panel p-2 sm:p-3">
        <div class="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-1.5 sm:gap-3">
          <div class="flex items-center gap-1 sm:gap-1.5 flex-nowrap overflow-x-auto no-scrollbar sm:overflow-visible w-full sm:w-auto" role="tablist" aria-label="商品类别筛选">
            <button
              v-for="cat in CATEGORIES"
              :key="cat.value"
              type="button"
              role="tab"
              :aria-selected="store.categoryFilter === cat.value"
              class="shrink-0 h-8 sm:h-8 rounded-sm border px-2 min-[390px]:px-2.5 sm:px-3 text-xs sm:text-[13px] font-medium whitespace-nowrap transition-colors"
              :class="
                store.categoryFilter === cat.value
                  ? 'border-accent bg-accent text-on-accent'
                  : 'border-subtle sm:border-transparent bg-inset sm:bg-transparent text-secondary hover:text-primary hover:bg-white/[0.04]'
              "
              @click="selectCategory(cat.value)"
            >
              {{ cat.label }}
            </button>
          </div>

          <div class="relative w-full sm:w-64">
            <Search class="size-3.5 text-muted absolute left-3 top-1/2 -translate-y-1/2 pointer-events-none" aria-hidden="true" />
            <input
              v-model="store.keyword"
              type="search"
              aria-label="搜索商城商品"
              placeholder="搜索游戏名、CDKey 或外设"
              class="h-8.5 sm:h-8 w-full rounded-sm border border-edge bg-inset pl-8.5 pr-8 text-base sm:text-[13px] text-primary placeholder:text-muted outline-none focus:border-accent"
              @input="onSearchInput"
            />
            <button
              v-if="store.keyword"
              type="button"
              aria-label="清空搜索关键词"
              class="absolute right-1.5 top-1/2 -translate-y-1/2 size-7 sm:size-6 grid place-items-center rounded-xs text-muted hover:text-primary"
              @click="clearSearch"
            >
              <X class="size-3.5" aria-hidden="true" />
            </button>
          </div>
        </div>

        <div class="flex items-center gap-1 min-[390px]:gap-1.5 flex-nowrap overflow-x-auto no-scrollbar sm:flex-wrap border-t border-subtle pt-1.5 sm:pt-2">
          <span class="hidden sm:inline text-xs text-muted mr-0.5 whitespace-nowrap">适用：</span>
          <button
            v-for="g in GAME_FILTERS"
            :key="g.value"
            type="button"
            class="shrink-0 h-7.5 sm:h-7 rounded-xs border px-2 min-[390px]:px-2.5 text-xs whitespace-nowrap transition-colors"
            :class="
              store.gameFilter === g.value
                ? 'border-link/40 bg-link/12 text-link font-medium'
                : 'border-subtle bg-inset text-secondary hover:text-primary'
            "
            @click="selectGame(g.value)"
          >
            {{ g.label }}
          </button>
        </div>
      </div>

      <!-- Error State -->
      <div
        v-if="store.errorProducts"
        role="alert"
        class="rounded-md border border-danger/35 bg-danger/10 p-5 flex items-center justify-between gap-4"
      >
        <div class="flex items-center gap-2.5 text-sm text-danger">
          <AlertCircle class="size-4 shrink-0" aria-hidden="true" />
          <span>{{ store.errorProducts }}</span>
        </div>
        <button
          type="button"
          class="h-8 rounded-sm border border-edge bg-card px-3 text-xs font-medium text-primary hover:bg-elevated"
          @click="store.fetchProducts()"
        >
          重试加载
        </button>
      </div>

      <!-- Loading Skeleton Grid -->
      <div
        v-else-if="store.loadingProducts"
        role="status"
        aria-busy="true"
        aria-label="正在加载商城商品"
        class="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4.5"
      >
        <div
          v-for="n in 6"
          :key="n"
          class="rounded-md border border-subtle bg-card overflow-hidden"
        >
          <div class="gp-skeleton aspect-video w-full" />
          <div class="p-4 flex flex-col gap-2">
            <div class="gp-skeleton h-4 w-1/3 rounded-xs" />
            <div class="gp-skeleton h-5 w-5/6 rounded-xs" />
            <div class="gp-skeleton h-4 w-full rounded-xs" />
          </div>
        </div>
      </div>

      <!-- Empty Filter Result -->
      <div
        v-else-if="store.products.length === 0"
        class="gp-card-surface rounded-md py-14 px-6 text-center"
      >
        <p class="m-0 mb-3 text-sm text-secondary">
          当前筛选条件下未找到匹配的自营商品
        </p>
        <button
          type="button"
          class="gp-pressable h-9 rounded-sm border border-edge bg-elevated px-4 text-xs font-semibold text-primary hover:border-strong inline-flex items-center gap-1.5"
          @click="store.resetFilters()"
        >
          <RotateCcw class="size-3.5" aria-hidden="true" />
          <span>重置筛选条件</span>
        </button>
      </div>

      <!-- 3-Column Storefront Product Grid -->
      <div v-else class="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4.5">
        <ProductCard
          v-for="item in store.products"
          :key="item.id"
          :product="item"
          variant="grid"
          @buy="emit('buyProduct', $event)"
        />
      </div>
    </div>
  </section>
</template>
