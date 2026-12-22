<script setup lang="ts">
import { computed } from 'vue'
import type { Product } from '@/types/api'
import {
  calcDiscountPercent,
  deriveProductCoverCaption,
  formatCategoryLabel,
  formatGameTagDisplay,
  segmentProductTitle,
} from '@/utils/gameArtwork'
import GameCoverArt from './GameCoverArt.vue'

const props = withDefaults(
  defineProps<{
    product: Product
    variant?: 'grid' | 'compact'
  }>(),
  {
    variant: 'grid',
  },
)

const emit = defineEmits<{
  buy: [product: Product]
}>()

const discount = computed(() =>
  calcDiscountPercent(Number(props.product.original_price), Number(props.product.sale_price)),
)

const soldOut = computed(
  () => typeof props.product.stock === 'number' && props.product.stock <= 0,
)

const coverCaption = computed(() => deriveProductCoverCaption(props.product))
const titleSegments = computed(() => segmentProductTitle(props.product.title))
</script>

<template>
  <!-- Variant A: Compact Horizontal Steam Strip (embedded inside AI Chat replies) -->
  <article
    v-if="variant === 'compact'"
    class="gp-interactive-card grid grid-cols-1 sm:grid-cols-[112px_1fr_auto] items-center gap-3 rounded-md border border-edge bg-inset p-2.5"
  >
    <div class="h-28 w-full sm:h-[63px] sm:w-[112px] shrink-0 overflow-hidden rounded-sm border border-subtle">
      <GameCoverArt
        :game-hint="`${product.game_tag} ${product.title}`"
        :category="product.category"
        :sku="product.sku"
        :cover-url="product.cover_url"
        label=""
      />
    </div>

    <div class="min-w-0">
      <div class="mb-1 flex flex-wrap items-center gap-2 text-xs">
        <span class="rounded-xs bg-elevated px-1.5 py-0.5 text-secondary whitespace-nowrap">
          {{ formatCategoryLabel(product.category) }}
        </span>
        <span class="font-semibold text-gold tabular-nums whitespace-nowrap">
          ★ {{ Number(product.rating ?? 4.9).toFixed(1) }}
        </span>
        <span
          v-if="typeof product.stock === 'number'"
          class="text-muted tabular-nums whitespace-nowrap"
        >
          {{ soldOut ? '已售罄' : `现货 ${product.stock}` }}
        </span>
      </div>
      <h4 class="line-clamp-1 text-[13.5px] font-semibold text-primary" :title="product.title">
        {{ product.title }}
      </h4>
      <p class="truncate text-xs text-muted" :title="product.highlights || product.subtitle">
        {{ product.highlights || product.subtitle }}
      </p>
    </div>

    <div class="flex items-center justify-between sm:justify-end gap-2 shrink-0">
      <div class="inline-flex items-stretch overflow-hidden rounded-xs border border-subtle bg-canvas tabular-nums">
        <span
          v-if="discount > 0"
          class="grid place-items-center bg-discount-bg px-2 text-xs font-bold text-discount-fg whitespace-nowrap"
        >
          -{{ discount }}%
        </span>
        <div class="flex flex-col items-end justify-center px-2 py-0.5 leading-tight">
          <span
            v-if="discount > 0"
            class="text-[11px] text-muted line-through"
          >
            ¥{{ Number(product.original_price).toFixed(0) }}
          </span>
          <span class="text-[13.5px] font-bold text-discount-fg">
            ¥{{ Number(product.sale_price) }}
          </span>
        </div>
      </div>

      <button
        type="button"
        :disabled="soldOut"
        class="gp-pressable h-10 sm:h-9 rounded-sm bg-buy-bg px-3.5 text-[13px] font-semibold text-on-buy hover:bg-buy-hover whitespace-nowrap"
        @click="emit('buy', product)"
      >
        {{ soldOut ? '已售罄' : '立即购买' }}
      </button>
    </div>
  </article>

  <!-- Variant B: Storefront 16:9 Cover Grid Card -->
  <article
    v-else
    class="gp-card-surface gp-interactive-card flex flex-col overflow-hidden rounded-md"
  >
    <div class="relative aspect-video w-full overflow-hidden border-b border-subtle bg-inset">
      <GameCoverArt
        :game-hint="`${product.game_tag} ${product.title}`"
        :category="product.category"
        :sku="product.sku"
        :cover-url="product.cover_url"
        :label="coverCaption"
      />
      <span
        class="pointer-events-none absolute top-2.5 left-2.5 rounded-xs border border-white/15 bg-canvas/88 px-2 py-0.5 text-[11px] font-semibold tracking-wide text-primary"
      >
        {{ formatCategoryLabel(product.category) }}
      </span>
    </div>

    <div class="flex flex-1 flex-col gap-1 sm:gap-1.5 px-3.5 sm:px-4 pt-2.5 sm:pt-3.5 pb-2 sm:pb-3">
      <div class="flex items-center justify-between gap-2 text-xs text-muted">
        <span class="truncate">{{ formatGameTagDisplay(product.game_tag) }}</span>
        <span class="inline-flex items-center gap-2 shrink-0 tabular-nums">
          <span class="font-semibold text-gold">★ {{ Number(product.rating ?? 4.9).toFixed(1) }}</span>
          <span v-if="typeof product.stock === 'number'">
            {{ soldOut ? '已售罄' : `库存 ${product.stock}` }}
          </span>
        </span>
      </div>

      <h3
        class="line-clamp-2 md:min-h-[42px] text-[15px] leading-snug font-semibold text-primary"
        :title="product.title"
      >
        <template v-for="(seg, idx) in titleSegments" :key="idx">
          <span v-if="seg.trim()" class="inline-block whitespace-pre">{{ seg }}</span>
          <span v-else class="whitespace-pre">{{ seg }}</span>
        </template>
      </h3>

      <p class="line-clamp-2 md:min-h-[42px] text-[13px] leading-relaxed text-secondary">
        {{ product.highlights || product.subtitle }}
      </p>
    </div>

    <div class="flex items-center justify-between gap-2.5 border-t border-subtle bg-inset px-3.5 py-2 sm:py-2.5">
      <div class="inline-flex items-stretch overflow-hidden rounded-xs border border-subtle bg-canvas tabular-nums">
        <span
          v-if="discount > 0"
          class="grid place-items-center bg-discount-bg px-2 text-[13px] font-bold text-discount-fg whitespace-nowrap"
        >
          -{{ discount }}%
        </span>
        <div class="flex flex-col items-end justify-center px-2.5 py-0.5 leading-tight">
          <span
            v-if="discount > 0"
            class="text-[11px] text-muted line-through"
          >
            ¥{{ Number(product.original_price).toFixed(0) }}
          </span>
          <span class="text-sm font-bold text-discount-fg">
            ¥{{ Number(product.sale_price) }}
          </span>
        </div>
      </div>

      <button
        type="button"
        :disabled="soldOut"
        class="gp-pressable h-10 sm:h-9 rounded-sm bg-buy-bg px-4 sm:px-3.5 text-[13px] font-semibold text-on-buy hover:bg-buy-hover whitespace-nowrap"
        @click="emit('buy', product)"
      >
        {{ soldOut ? '已售罄' : '立即购买' }}
      </button>
    </div>
  </article>
</template>
