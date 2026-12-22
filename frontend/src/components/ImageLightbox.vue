<script setup lang="ts">
import { ref, watch } from 'vue'
import { X } from 'lucide-vue-next'

const props = defineProps<{
  src: string
  alt: string
}>()

const emit = defineEmits<{
  close: []
}>()

const dialogEl = ref<HTMLDialogElement | null>(null)

watch(
  () => props.src,
  (val) => {
    const dlg = dialogEl.value
    if (!dlg) return
    if (val && !dlg.open) dlg.showModal()
    else if (!val && dlg.open) dlg.close()
  },
)

function onBackdropClick(e: MouseEvent) {
  if (e.target === dialogEl.value) emit('close')
}
</script>

<template>
  <dialog
    ref="dialogEl"
    aria-labelledby="gp-lightbox-title"
    class="m-auto max-w-[92vw] max-h-[90dvh] rounded-lg border border-strong bg-panel p-2 text-primary shadow-2xl backdrop:bg-[#070a0f]/85 backdrop:backdrop-blur-xs"
    @close="emit('close')"
    @click="onBackdropClick"
  >
    <div v-if="src" class="flex flex-col gap-2">
      <div class="flex items-center justify-between px-2 pt-1">
        <h2 id="gp-lightbox-title" class="m-0 truncate text-xs font-medium text-secondary max-w-[70vw]">
          {{ alt || '游戏截图预览' }}
        </h2>
        <button
          type="button"
          aria-label="关闭截图预览"
          class="size-7 grid place-items-center rounded-xs text-muted hover:bg-elevated hover:text-primary"
          @click="emit('close')"
        >
          <X class="size-4" aria-hidden="true" />
        </button>
      </div>
      <img
        :src="src"
        :alt="alt || '游戏截图预览'"
        class="max-h-[80dvh] max-w-[88vw] rounded-sm object-contain block"
      />
    </div>
  </dialog>
</template>
