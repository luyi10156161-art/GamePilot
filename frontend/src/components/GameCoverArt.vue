<script setup lang="ts">
import { computed, ref, useId, watch } from 'vue'
import {
  detectGameArtTheme,
  resolveThemeArtUrl,
  type GameArtTheme,
} from '@/utils/gameArtwork'

const props = withDefaults(
  defineProps<{
    theme?: GameArtTheme
    gameHint?: string
    category?: string
    sku?: string
    label?: string
    coverUrl?: string
    objectPosition?: string
  }>(),
  {
    gameHint: '',
    category: '',
    sku: '',
    label: '',
    coverUrl: '',
    objectPosition: 'center center',
  },
)

const uid = useId()
const customImgFailed = ref(false)
const localArtFailed = ref(false)

watch(
  () => props.coverUrl,
  () => {
    customImgFailed.value = false
  },
)

const resolvedTheme = computed<GameArtTheme>(
  () => props.theme || detectGameArtTheme(props.gameHint, props.category, props.sku),
)

const activeImageSrc = computed(() => {
  if (props.coverUrl && !customImgFailed.value) return props.coverUrl
  if (!localArtFailed.value) return resolveThemeArtUrl(resolvedTheme.value)
  return ''
})

function onImageError() {
  if (props.coverUrl && !customImgFailed.value) {
    customImgFailed.value = true
  } else {
    localArtFailed.value = true
  }
}

const glowId = computed(() => `gp-glow-${uid}`)
const scrimId = computed(() => `gp-scrim-${uid}`)
</script>

<template>
  <div class="relative size-full overflow-hidden bg-inset select-none">
    <template v-if="activeImageSrc">
      <img
        :src="activeImageSrc"
        :alt="label || gameHint || '游戏封面'"
        loading="lazy"
        decoding="async"
        class="gp-cover-zoom block size-full object-cover"
        :style="{ objectPosition }"
        @error="onImageError"
      />
      <div
        v-if="label"
        class="pointer-events-none absolute inset-x-0 bottom-0 bg-linear-to-t from-canvas/94 via-canvas/58 to-transparent px-3.5 pt-8 pb-2.5"
      >
        <span class="block truncate text-[15px] font-bold tracking-tight text-white drop-shadow-[0_1px_2px_rgba(0,0,0,0.85)]">
          {{ label }}
        </span>
      </div>
    </template>

    <!-- Black Myth: Wukong Standard (Obsidian & Gold Staff) -->
    <svg
      v-else-if="resolvedTheme === 'bmw'"
      class="gp-cover-zoom block size-full"
      viewBox="0 0 320 180"
      xmlns="http://www.w3.org/2000/svg"
      role="img"
      :aria-label="label || '黑神话：悟空标准版封面'"
    >
      <defs>
        <radialGradient :id="glowId" cx="74%" cy="34%" r="54%">
          <stop offset="0%" stop-color="#ebb244" stop-opacity="0.44" />
          <stop offset="100%" stop-color="#19130b" stop-opacity="0" />
        </radialGradient>
        <linearGradient :id="scrimId" x1="0" y1="0.45" x2="0" y2="1">
          <stop offset="0%" stop-color="#0a0e14" stop-opacity="0" />
          <stop offset="100%" stop-color="#0a0e14" stop-opacity="0.72" />
        </linearGradient>
      </defs>
      <rect width="320" height="180" fill="#19130b" />
      <rect width="320" height="180" :fill="`url(#${glowId})`" />
      <circle cx="232" cy="60" r="38" fill="none" stroke="#ebb244" stroke-opacity="0.52" stroke-width="1.5" />
      <path d="M0 144 L76 104 L144 128 L218 84 L320 136 L320 180 L0 180 Z" fill="#0c0907" />
      <path d="M172 26 L178 148" stroke="#f0be59" stroke-width="3.2" stroke-linecap="round" />
      <path d="M168 40 L182 40 M169 134 L181 134" stroke="#f7dfa0" stroke-width="2" />
      <rect v-if="label" width="320" height="180" :fill="`url(#${scrimId})`" />
      <text v-if="label" x="14" y="163" fill="#eef2f6" font-size="15.5" font-weight="700">
        {{ label }}
      </text>
    </svg>

    <!-- Black Myth: Wukong Deluxe (Bronze Diamond & Headband Relic) -->
    <svg
      v-else-if="resolvedTheme === 'bmw-dlx'"
      class="gp-cover-zoom block size-full"
      viewBox="0 0 320 180"
      xmlns="http://www.w3.org/2000/svg"
      role="img"
      :aria-label="label || '黑神话：悟空豪华版封面'"
    >
      <defs>
        <radialGradient :id="glowId" cx="72%" cy="38%" r="56%">
          <stop offset="0%" stop-color="#f5b841" stop-opacity="0.48" />
          <stop offset="100%" stop-color="#1d140b" stop-opacity="0" />
        </radialGradient>
        <linearGradient :id="scrimId" x1="0" y1="0.45" x2="0" y2="1">
          <stop offset="0%" stop-color="#0a0e14" stop-opacity="0" />
          <stop offset="100%" stop-color="#0a0e14" stop-opacity="0.72" />
        </linearGradient>
      </defs>
      <rect width="320" height="180" fill="#1d140b" />
      <rect width="320" height="180" :fill="`url(#${glowId})`" />
      <rect
        x="198"
        y="30"
        width="74"
        height="74"
        rx="4"
        fill="none"
        stroke="#f5b841"
        stroke-opacity="0.62"
        stroke-width="2"
        transform="rotate(45 235 67)"
      />
      <path d="M188 54 C216 32 254 32 282 54" fill="none" stroke="#f7dfa0" stroke-opacity="0.72" stroke-width="2" />
      <path d="M0 144 L100 100 L190 132 L320 88 L320 180 L0 180 Z" fill="#0d0b09" />
      <rect v-if="label" width="320" height="180" :fill="`url(#${scrimId})`" />
      <text v-if="label" x="14" y="163" fill="#eef2f6" font-size="15.5" font-weight="700">
        {{ label }}
      </text>
    </svg>

    <!-- Phantom Blade (Dark Wuxia Crimson Slash) -->
    <svg
      v-else-if="resolvedTheme === 'pbz'"
      class="gp-cover-zoom block size-full"
      viewBox="0 0 320 180"
      xmlns="http://www.w3.org/2000/svg"
      role="img"
      :aria-label="label || '影之刃主题封面'"
    >
      <defs>
        <radialGradient :id="glowId" cx="72%" cy="38%" r="55%">
          <stop offset="0%" stop-color="#e04f5f" stop-opacity="0.34" />
          <stop offset="100%" stop-color="#170f13" stop-opacity="0" />
        </radialGradient>
        <linearGradient :id="scrimId" x1="0" y1="0.45" x2="0" y2="1">
          <stop offset="0%" stop-color="#0a0e14" stop-opacity="0" />
          <stop offset="100%" stop-color="#0a0e14" stop-opacity="0.72" />
        </linearGradient>
      </defs>
      <rect width="320" height="180" fill="#170f13" />
      <rect width="320" height="180" :fill="`url(#${glowId})`" />
      <path d="M178 18 L286 140" stroke="#e04f5f" stroke-width="4.2" stroke-linecap="round" />
      <path d="M214 18 L298 118" stroke="#e04f5f" stroke-opacity="0.38" stroke-width="2" />
      <path d="M0 140 L108 110 L214 142 L320 100 L320 180 L0 180 Z" fill="#0d0a0c" />
      <rect v-if="label" width="320" height="180" :fill="`url(#${scrimId})`" />
      <text v-if="label" x="14" y="163" fill="#eef2f6" font-size="15.5" font-weight="700">
        {{ label }}
      </text>
    </svg>

    <!-- Teamfight Tactics (Hexagon Board Constellation) -->
    <svg
      v-else-if="resolvedTheme === 'tft'"
      class="gp-cover-zoom block size-full"
      viewBox="0 0 320 180"
      xmlns="http://www.w3.org/2000/svg"
      role="img"
      :aria-label="label || '云顶之弈主题封面'"
    >
      <defs>
        <radialGradient :id="glowId" cx="72%" cy="38%" r="55%">
          <stop offset="0%" stop-color="#1a9fff" stop-opacity="0.34" />
          <stop offset="100%" stop-color="#0e1928" stop-opacity="0" />
        </radialGradient>
        <linearGradient :id="scrimId" x1="0" y1="0.45" x2="0" y2="1">
          <stop offset="0%" stop-color="#0a0e14" stop-opacity="0" />
          <stop offset="100%" stop-color="#0a0e14" stop-opacity="0.72" />
        </linearGradient>
      </defs>
      <rect width="320" height="180" fill="#0e1928" />
      <rect width="320" height="180" :fill="`url(#${glowId})`" />
      <polygon
        points="232,26 270,48 270,92 232,114 194,92 194,48"
        fill="none"
        stroke="#4cb3ff"
        stroke-opacity="0.72"
        stroke-width="2"
      />
      <polygon
        points="172,62 210,84 210,128 172,150 134,128 134,84"
        fill="none"
        stroke="#3fd19a"
        stroke-opacity="0.52"
        stroke-width="1.6"
      />
      <circle cx="232" cy="70" r="7.5" fill="#4cb3ff" fill-opacity="0.65" />
      <rect v-if="label" width="320" height="180" :fill="`url(#${scrimId})`" />
      <text v-if="label" x="14" y="163" fill="#eef2f6" font-size="15.5" font-weight="700">
        {{ label }}
      </text>
    </svg>

    <!-- Flydigi Pro Action Controller Peripheral -->
    <svg
      v-else-if="resolvedTheme === 'pad-pro'"
      class="gp-cover-zoom block size-full"
      viewBox="0 0 320 180"
      xmlns="http://www.w3.org/2000/svg"
      role="img"
      :aria-label="label || '飞智冰原狼手柄封面'"
    >
      <defs>
        <radialGradient :id="glowId" cx="50%" cy="46%" r="54%">
          <stop offset="0%" stop-color="#4cb3ff" stop-opacity="0.22" />
          <stop offset="100%" stop-color="#111a26" stop-opacity="0" />
        </radialGradient>
        <linearGradient :id="scrimId" x1="0" y1="0.45" x2="0" y2="1">
          <stop offset="0%" stop-color="#0a0e14" stop-opacity="0" />
          <stop offset="100%" stop-color="#0a0e14" stop-opacity="0.72" />
        </linearGradient>
      </defs>
      <rect width="320" height="180" fill="#111a26" />
      <rect width="320" height="180" :fill="`url(#${glowId})`" />
      <path
        d="M74 114 C64 82 82 56 112 56 L208 56 C238 56 256 82 246 114 C240 134 220 136 208 120 L194 104 L126 104 L112 120 C100 136 80 134 74 114 Z"
        fill="#233347"
        stroke="#4cb3ff"
        stroke-opacity="0.64"
        stroke-width="2"
      />
      <circle cx="114" cy="82" r="10" fill="none" stroke="#4cb3ff" stroke-width="2" />
      <circle cx="198" cy="76" r="3.5" fill="#beee11" />
      <circle cx="210" cy="84" r="3.5" fill="#4cb3ff" />
      <circle cx="198" cy="92" r="3.5" fill="#ebb244" />
      <circle cx="186" cy="84" r="3.5" fill="#eef2f6" />
      <rect v-if="label" width="320" height="180" :fill="`url(#${scrimId})`" />
      <text v-if="label" x="14" y="163" fill="#eef2f6" font-size="15.5" font-weight="700">
        {{ label }}
      </text>
    </svg>

    <!-- Xbox Series Wireless Controller + Receiver Set -->
    <svg
      v-else-if="resolvedTheme === 'pad-elite'"
      class="gp-cover-zoom block size-full"
      viewBox="0 0 320 180"
      xmlns="http://www.w3.org/2000/svg"
      role="img"
      :aria-label="label || 'Xbox 无线手柄套装封面'"
    >
      <defs>
        <radialGradient :id="glowId" cx="62%" cy="42%" r="54%">
          <stop offset="0%" stop-color="#7ab317" stop-opacity="0.24" />
          <stop offset="100%" stop-color="#121820" stop-opacity="0" />
        </radialGradient>
        <linearGradient :id="scrimId" x1="0" y1="0.45" x2="0" y2="1">
          <stop offset="0%" stop-color="#0a0e14" stop-opacity="0" />
          <stop offset="100%" stop-color="#0a0e14" stop-opacity="0.72" />
        </linearGradient>
      </defs>
      <rect width="320" height="180" fill="#121820" />
      <rect width="320" height="180" :fill="`url(#${glowId})`" />
      <path
        d="M84 114 C74 80 92 54 122 54 L198 54 C228 54 246 80 236 114 C230 132 212 134 200 118 L186 102 L134 102 L120 118 C108 134 90 132 84 114 Z"
        fill="#1e2730"
        stroke="#7ab317"
        stroke-opacity="0.70"
        stroke-width="2"
      />
      <circle cx="160" cy="68" r="8" fill="#11161f" stroke="#beee11" stroke-width="1.6" />
      <circle cx="160" cy="68" r="2.5" fill="#beee11" />
      <circle cx="118" cy="78" r="8" fill="none" stroke="#8c9cb0" stroke-width="1.8" />
      <path d="M254 44 C266 56 266 76 254 88" fill="none" stroke="#beee11" stroke-opacity="0.65" stroke-width="2" stroke-linecap="round" />
      <path d="M266 36 C282 52 282 80 266 96" fill="none" stroke="#7ab317" stroke-opacity="0.45" stroke-width="2" stroke-linecap="round" />
      <rect v-if="label" width="320" height="180" :fill="`url(#${scrimId})`" />
      <text v-if="label" x="14" y="163" fill="#eef2f6" font-size="15.5" font-weight="700">
        {{ label }}
      </text>
    </svg>

    <!-- Multimodal Screenshot Vision -->
    <svg
      v-else-if="resolvedTheme === 'vision'"
      class="gp-cover-zoom block size-full"
      viewBox="0 0 320 180"
      xmlns="http://www.w3.org/2000/svg"
      role="img"
      :aria-label="label || '多模态截图识图封面'"
    >
      <defs>
        <linearGradient :id="scrimId" x1="0" y1="0.45" x2="0" y2="1">
          <stop offset="0%" stop-color="#0a0e14" stop-opacity="0" />
          <stop offset="100%" stop-color="#0a0e14" stop-opacity="0.72" />
        </linearGradient>
      </defs>
      <rect width="320" height="180" fill="#181410" />
      <rect
        x="166"
        y="28"
        width="126"
        height="82"
        rx="4"
        fill="#11161f"
        stroke="#f59247"
        stroke-opacity="0.72"
        stroke-width="1.6"
      />
      <path d="M180 90 L210 60 L234 80 L258 52 L280 90" fill="none" stroke="#f59247" stroke-width="2" />
      <rect v-if="label" width="320" height="180" :fill="`url(#${scrimId})`" />
      <text v-if="label" x="14" y="163" fill="#eef2f6" font-size="15.5" font-weight="700">
        {{ label }}
      </text>
    </svg>

    <!-- Low-Latency Accelerator -->
    <svg
      v-else
      class="gp-cover-zoom block size-full"
      viewBox="0 0 320 180"
      xmlns="http://www.w3.org/2000/svg"
      role="img"
      :aria-label="label || '低延迟游戏加速封面'"
    >
      <defs>
        <radialGradient :id="glowId" cx="72%" cy="34%" r="55%">
          <stop offset="0%" stop-color="#3fd19a" stop-opacity="0.26" />
          <stop offset="100%" stop-color="#101c1a" stop-opacity="0" />
        </radialGradient>
        <linearGradient :id="scrimId" x1="0" y1="0.45" x2="0" y2="1">
          <stop offset="0%" stop-color="#0a0e14" stop-opacity="0" />
          <stop offset="100%" stop-color="#0a0e14" stop-opacity="0.72" />
        </linearGradient>
      </defs>
      <rect width="320" height="180" fill="#101c1a" />
      <rect width="320" height="180" :fill="`url(#${glowId})`" />
      <path
        d="M52 106 L112 72 L166 94 L236 48 L274 66"
        fill="none"
        stroke="#3fd19a"
        stroke-width="2.5"
        stroke-linecap="round"
      />
      <circle cx="236" cy="48" r="5" fill="#beee11" />
      <rect v-if="label" width="320" height="180" :fill="`url(#${scrimId})`" />
      <text v-if="label" x="14" y="163" fill="#eef2f6" font-size="15.5" font-weight="700">
        {{ label }}
      </text>
    </svg>
  </div>
</template>
