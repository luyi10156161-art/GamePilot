<script setup lang="ts">
import { computed, ref } from 'vue'
import { Check, Cpu, Pencil, Plus, X } from 'lucide-vue-next'
import { useProfileStore } from '@/stores/profile'
import { formatProfileKey, PROFILE_PRESET_OPTIONS } from '@/utils/gameArtwork'

const profileStore = useProfileStore()

const adding = ref(false)
const newKey = ref('gpu')
const customKey = ref('')
const newValue = ref('')

const editingKey = ref('')
const editingValue = ref('')

const entries = computed(() => Object.entries(profileStore.profile || {}))

const activePlaceholder = computed(() => {
  const hit = PROFILE_PRESET_OPTIONS.find((o) => o.key === newKey.value)
  return hit ? hit.placeholder : '输入属性值'
})

function openAddForm() {
  adding.value = true
  const existing = new Set(Object.keys(profileStore.profile))
  const nextPreset = PROFILE_PRESET_OPTIONS.find((o) => !existing.has(o.key))
  newKey.value = nextPreset ? nextPreset.key : 'gpu'
  customKey.value = ''
  newValue.value = ''
}

async function submitAdd() {
  const finalKey = newKey.value === '__custom__' ? customKey.value.trim() : newKey.value
  if (!finalKey || !newValue.value.trim()) return
  const ok = await profileStore.saveEntry(finalKey, newValue.value)
  if (ok) {
    adding.value = false
    newValue.value = ''
    customKey.value = ''
  }
}

function startRowEdit(k: string, val: string) {
  editingKey.value = k
  editingValue.value = val
}

async function commitRowEdit(k: string) {
  if (!editingValue.value.trim()) {
    editingKey.value = ''
    return
  }
  await profileStore.saveEntry(k, editingValue.value)
  editingKey.value = ''
}
</script>

<template>
  <section class="px-4 py-3.5 border-b border-subtle">
    <div class="flex items-center justify-between gap-2 mb-2.5">
      <h2 class="text-[13px] font-semibold text-primary flex items-center gap-1.5 m-0">
        <Cpu class="size-4 text-muted shrink-0" aria-hidden="true" />
        <span>玩家配置与画像</span>
      </h2>
      <button
        type="button"
        class="inline-flex items-center gap-1 rounded-xs px-2 py-1.5 sm:py-0.5 text-xs font-medium text-link hover:bg-link/10 transition-colors"
        @click="adding ? (adding = false) : openAddForm()"
      >
        <Plus v-if="!adding" class="size-3.5" aria-hidden="true" />
        <span>{{ adding ? '收起' : '添加' }}</span>
      </button>
    </div>

    <!-- Add Attribute Form -->
    <form
      v-if="adding"
      class="mb-3 flex flex-col gap-2 rounded-sm border border-edge bg-inset p-2.5"
      @submit.prevent="submitAdd"
    >
      <div class="flex flex-col gap-1">
        <label for="gp-prof-key" class="text-xs text-muted">属性类别</label>
        <select
          id="gp-prof-key"
          v-model="newKey"
          class="h-8 rounded-xs border border-edge bg-card px-2 text-xs text-primary outline-none focus:border-accent"
        >
          <option v-for="opt in PROFILE_PRESET_OPTIONS" :key="opt.key" :value="opt.key">
            {{ opt.label }}
          </option>
          <option value="__custom__">自定义属性名称</option>
        </select>
      </div>

      <div v-if="newKey === '__custom__'" class="flex flex-col gap-1">
        <label for="gp-prof-custom" class="text-xs text-muted">自定义名称</label>
        <input
          id="gp-prof-custom"
          v-model="customKey"
          type="text"
          maxlength="32"
          placeholder="例如 显示器分辨率"
          class="h-8 rounded-xs border border-edge bg-card px-2 text-xs text-primary outline-none focus:border-accent"
        />
      </div>

      <div class="flex flex-col gap-1">
        <label for="gp-prof-val" class="text-xs text-muted">配置或偏好内容</label>
        <input
          id="gp-prof-val"
          v-model="newValue"
          type="text"
          maxlength="160"
          :placeholder="activePlaceholder"
          class="h-8 rounded-xs border border-edge bg-card px-2 text-xs text-primary outline-none focus:border-accent"
        />
      </div>

      <div class="flex justify-end gap-1.5 pt-0.5">
        <button
          type="button"
          class="h-7 rounded-xs border border-subtle bg-card px-2.5 text-xs text-secondary hover:text-primary"
          @click="adding = false"
        >
          取消
        </button>
        <button
          type="submit"
          :disabled="profileStore.saving"
          class="gp-pressable h-7 rounded-xs bg-accent px-3 text-xs font-bold text-on-accent hover:bg-accent-hover"
        >
          保存配置
        </button>
      </div>
    </form>

    <!-- Loading Skeleton -->
    <div v-if="profileStore.loading" class="flex flex-col gap-2" role="status" aria-busy="true">
      <div v-for="n in 3" :key="n" class="gp-skeleton h-8 rounded-xs" />
    </div>

    <!-- Empty Profile State -->
    <div
      v-else-if="entries.length === 0"
      class="rounded-sm border border-subtle bg-inset px-3 py-3 text-xs text-muted leading-relaxed"
    >
      <p class="m-0">暂无玩家硬件或偏好记录。在对话中提及显卡、内存、流派偏好会自动记住，也可点击右上角手动添加。</p>
    </div>

    <!-- Flat Two-Level Spec Rows -->
    <dl v-else class="flex flex-col m-0">
      <div
        v-for="[k, val] in entries"
        :key="k"
        class="group grid grid-cols-[68px_1fr_auto] items-baseline gap-2 border-b border-subtle last:border-b-0 py-2 px-1.5 transition-colors"
        :class="
          profileStore.highlightedKeys.includes(k)
            ? 'rounded-xs bg-accent/[0.10] ring-1 ring-accent/35'
            : 'hover:bg-white/[0.025]'
        "
      >
        <dt class="text-xs text-muted truncate" :title="formatProfileKey(k)">
          {{ formatProfileKey(k) }}
        </dt>

        <dd class="m-0 min-w-0">
          <form
            v-if="editingKey === k"
            class="flex items-center gap-1"
            @submit.prevent="commitRowEdit(k)"
          >
            <input
              v-model="editingValue"
              type="text"
              :aria-label="`编辑 ${formatProfileKey(k)}`"
              class="h-7 min-w-0 flex-1 rounded-xs border border-accent bg-inset px-2 text-xs text-primary outline-none"
              @keydown.esc.stop="editingKey = ''"
            />
            <button
              type="submit"
              aria-label="确认修改"
              class="size-6 grid place-items-center rounded-xs text-ok hover:bg-elevated"
            >
              <Check class="size-3.5" aria-hidden="true" />
            </button>
          </form>
          <span v-else class="text-[13px] font-medium text-primary break-words">
            {{ val }}
          </span>
        </dd>

        <div
          v-if="editingKey !== k"
          class="inline-flex items-center gap-0.5 opacity-0 [@media(hover:none)]:opacity-85 group-hover:opacity-100 group-focus-within:opacity-100 transition-opacity"
        >
          <button
            type="button"
            :aria-label="`编辑 ${formatProfileKey(k)}`"
            class="size-8 sm:size-6 grid place-items-center rounded-xs text-muted hover:bg-elevated hover:text-primary"
            @click="startRowEdit(k, val)"
          >
            <Pencil class="size-3" aria-hidden="true" />
          </button>
          <button
            type="button"
            :aria-label="`删除 ${formatProfileKey(k)}`"
            class="size-8 sm:size-6 grid place-items-center rounded-xs text-muted hover:bg-elevated hover:text-danger"
            @click="profileStore.removeEntry(k)"
          >
            <X class="size-3.5" aria-hidden="true" />
          </button>
        </div>
      </div>
    </dl>

    <p
      v-if="profileStore.autoNote"
      role="status"
      aria-live="polite"
      class="mt-2 mb-0 flex items-center gap-1.5 text-xs text-link"
    >
      <Check class="size-3.5 shrink-0" aria-hidden="true" />
      <span class="truncate">{{ profileStore.autoNote }}</span>
    </p>
  </section>
</template>
