<script setup lang="ts">
import { ref, watch } from 'vue'
import { X } from 'lucide-vue-next'

const props = defineProps<{
  open: boolean
  title: string
  description: string
  confirmLabel?: string
  destructive?: boolean
}>()

const emit = defineEmits<{
  close: []
  confirm: []
}>()

const dialogEl = ref<HTMLDialogElement | null>(null)

watch(
  () => props.open,
  (isOpen) => {
    const dlg = dialogEl.value
    if (!dlg) return
    if (isOpen && !dlg.open) dlg.showModal()
    else if (!isOpen && dlg.open) dlg.close()
  },
)

function onBackdropClick(e: MouseEvent) {
  if (e.target === dialogEl.value) emit('close')
}
</script>

<template>
  <dialog
    ref="dialogEl"
    aria-labelledby="gp-confirm-dialog-title"
    class="m-auto w-[calc(100%_-_2rem)] max-w-[400px] rounded-lg border border-strong bg-card p-0 text-primary shadow-2xl backdrop:bg-[#070a0f]/78 backdrop:backdrop-blur-xs"
    @close="emit('close')"
    @click="onBackdropClick"
  >
    <header class="flex items-center justify-between border-b border-subtle bg-panel px-5 py-3.5">
      <h2 id="gp-confirm-dialog-title" class="m-0 text-[15px] font-semibold text-primary">
        {{ title }}
      </h2>
      <button
        type="button"
        aria-label="关闭确认弹窗"
        class="size-9 sm:size-7 grid place-items-center rounded-xs text-muted hover:bg-elevated hover:text-primary"
        @click="emit('close')"
      >
        <X class="size-4" aria-hidden="true" />
      </button>
    </header>

    <div class="px-5 py-4 text-[13.5px] leading-relaxed text-secondary">
      {{ description }}
    </div>

    <footer class="flex justify-end gap-2.5 border-t border-subtle bg-panel px-5 py-3">
      <button
        type="button"
        class="h-10 sm:h-9 rounded-sm border border-edge bg-card px-4 sm:px-3.5 text-[13px] font-medium text-primary hover:bg-elevated"
        @click="emit('close')"
      >
        取消
      </button>
      <button
        type="button"
        class="gp-pressable h-10 sm:h-9 rounded-sm px-4 text-[13px] font-bold"
        :class="
          destructive
            ? 'bg-danger text-[#160505] hover:opacity-90'
            : 'bg-accent text-on-accent hover:bg-accent-hover'
        "
        @click="emit('confirm')"
      >
        {{ confirmLabel || '确认操作' }}
      </button>
    </footer>
  </dialog>
</template>
