<script setup lang="ts">
import ThemePicker from './ThemePicker.vue'
import { ref } from 'vue'
import { BookOpen, Eye, EyeOff, KeyRound, Loader2, LogIn, ShoppingBag, TrendingUp } from 'lucide-vue-next'
import { useAuthStore } from '@/stores/auth'
import ToastHost from './ToastHost.vue'

const auth = useAuthStore()

const username = ref('gamer')
const password = ref('123456')
const showPassword = ref(false)
const userFieldErr = ref('')
const passFieldErr = ref('')

const PLATFORM_CAPABILITIES = [
  {
    icon: TrendingUp,
    title: '实时行情与硬件评估',
    desc: 'Steam 国区现价、跨平台史低比价与显卡流畅度实测。',
  },
  {
    icon: BookOpen,
    title: '双源攻略与截图诊断',
    desc: '结合游戏攻略和版本更新，分析你的截图并给出建议。',
  },
  {
    icon: ShoppingBag,
    title: '极光自营正版商城',
    desc: '官方渠道折扣 CDKey、云顶 PBE 专线加速与动作特调外设。',
  },
]

function fillDemo() {
  username.value = 'gamer'
  password.value = '123456'
  userFieldErr.value = ''
  passFieldErr.value = ''
  auth.errorMessage = ''
}

async function handleSubmit() {
  userFieldErr.value = ''
  passFieldErr.value = ''
  if (!username.value.trim()) {
    userFieldErr.value = '请输入登录用户名'
  }
  if (!password.value) {
    passFieldErr.value = '请输入登录密码'
  }
  if (userFieldErr.value || passFieldErr.value) return
  await auth.login(username.value, password.value)
}
</script>

<template>
  <main class="relative min-h-dvh w-full bg-canvas px-4 py-16 flex items-center justify-center">
    <ToastHost scope="auth" />
    <div class="absolute right-4 top-4 z-30">
      <ThemePicker />
    </div>

    <section
      class="gp-card-surface w-full max-w-[400px] md:max-w-[780px] rounded-lg overflow-hidden grid grid-cols-1 md:grid-cols-[1.06fr_1fr]"
      aria-label="GamePilot 游智领航账号登录"
    >
      <!-- Left Platform Brief (Desktop / Tablet) -->
      <div class="hidden md:flex flex-col justify-between border-r border-subtle bg-inset p-7">
        <div>
          <div class="flex items-center gap-3 mb-6">
            <div class="size-9 rounded-sm border border-edge bg-elevated grid place-items-center shrink-0" aria-hidden="true">
              <svg width="20" height="20" viewBox="0 0 24 24" fill="none">
                <path d="M4 12L12 4L20 12L12 20L4 12Z" stroke="var(--color-link)" stroke-width="1.8" />
                <path d="M9 12L12 9L15 12L12 15L9 12Z" fill="var(--color-highlight)" />
              </svg>
            </div>
            <div>
            <h1 id="login-heading" class="text-lg font-bold tracking-tight text-primary m-0">
              GamePilot 游智领航
            </h1>
            <p class="m-0 text-xs text-muted">极光游戏盒子旗下多智能体游戏决策平台</p>
            </div>
          </div>

          <ul class="m-0 p-0 list-none flex flex-col gap-4">
            <li
              v-for="cap in PLATFORM_CAPABILITIES"
              :key="cap.title"
              class="flex items-start gap-3"
            >
              <span class="mt-0.5 size-7 shrink-0 rounded-sm border border-subtle bg-panel grid place-items-center text-link">
                <component :is="cap.icon" class="size-3.5" aria-hidden="true" />
              </span>
              <div class="min-w-0">
                <div class="text-[13.5px] font-semibold text-primary leading-snug mb-0.5">
                  {{ cap.title }}
                </div>
                <p class="m-0 text-xs leading-relaxed text-secondary">
                  {{ cap.desc }}
                </p>
              </div>
            </li>
          </ul>
        </div>

        <div class="border-t border-subtle pt-4 text-xs text-muted">
          记住你的设备配置和操作偏好，下次提问无需重复说明。
        </div>
      </div>

      <!-- Right Auth Form -->
      <div class="bg-card flex flex-col">
        <!-- Mobile Header -->
        <div class="md:hidden border-b border-subtle bg-panel px-6 py-5">
          <div class="flex items-center gap-3">
            <div class="size-8 rounded-sm border border-edge bg-elevated grid place-items-center shrink-0" aria-hidden="true">
              <svg width="18" height="18" viewBox="0 0 24 24" fill="none">
                <path d="M4 12L12 4L20 12L12 20L4 12Z" stroke="var(--color-link)" stroke-width="1.8" />
                <path d="M9 12L12 9L15 12L12 15L9 12Z" fill="var(--color-highlight)" />
              </svg>
            </div>
            <div>
              <h1 class="m-0 text-base font-bold tracking-tight text-primary">
                GamePilot 游智领航
              </h1>
              <p class="m-0 text-xs text-muted">极光游戏盒子旗下多智能体决策与商城平台</p>
            </div>
          </div>
        </div>

        <form class="flex-1 flex flex-col justify-center gap-4 px-6 py-6 sm:px-7" novalidate @submit.prevent="handleSubmit">
          <div class="hidden md:block mb-1">
            <h2 class="m-0 text-base font-semibold text-primary">账号登录</h2>
            <p class="m-0 mt-1 text-xs text-muted">登录后自动同步你的硬件配置、历史会话与订单凭证</p>
          </div>

          <div
            v-if="auth.errorMessage"
            role="alert"
            class="rounded-sm border border-danger/35 bg-danger/10 px-3 py-2.5 text-xs text-danger"
          >
            {{ auth.errorMessage }}
          </div>

          <div class="flex flex-col gap-1.5" :data-invalid="Boolean(userFieldErr) || undefined">
            <label for="gp-login-user" class="text-[13px] font-medium text-secondary">
              账号名称
            </label>
            <input
              id="gp-login-user"
              v-model="username"
              type="text"
              autocomplete="username"
              :aria-invalid="Boolean(userFieldErr)"
              :aria-describedby="userFieldErr ? 'gp-user-err' : undefined"
              class="h-11 w-full rounded-sm border border-edge bg-inset px-3 text-base sm:text-sm text-primary outline-none focus:border-accent"
              placeholder="请输入玩家账号"
              @input="userFieldErr = ''"
            />
            <p v-if="userFieldErr" id="gp-user-err" class="text-xs text-danger">
              {{ userFieldErr }}
            </p>
          </div>

          <div class="flex flex-col gap-1.5" :data-invalid="Boolean(passFieldErr) || undefined">
            <label for="gp-login-pass" class="text-[13px] font-medium text-secondary">
              登录密码
            </label>
            <div class="relative flex items-center">
              <input
                id="gp-login-pass"
                v-model="password"
                :type="showPassword ? 'text' : 'password'"
                autocomplete="current-password"
                :aria-invalid="Boolean(passFieldErr)"
                :aria-describedby="passFieldErr ? 'gp-pass-err' : undefined"
                class="h-11 w-full rounded-sm border border-edge bg-inset pl-3 pr-10 text-base sm:text-sm text-primary outline-none focus:border-accent"
                placeholder="请输入密码"
                @input="passFieldErr = ''"
              />
              <button
                type="button"
                :aria-label="showPassword ? '隐藏密码' : '显示密码'"
                class="absolute right-2 size-8 grid place-items-center rounded-xs text-muted hover:text-primary"
                @click="showPassword = !showPassword"
              >
                <EyeOff v-if="showPassword" class="size-4" aria-hidden="true" />
                <Eye v-else class="size-4" aria-hidden="true" />
              </button>
            </div>
            <p v-if="passFieldErr" id="gp-pass-err" class="text-xs text-danger">
              {{ passFieldErr }}
            </p>
          </div>

          <button
            type="submit"
            :disabled="auth.loading"
            class="gp-pressable mt-1 h-11 w-full rounded-sm bg-accent text-sm font-bold text-on-accent hover:bg-accent-hover inline-flex items-center justify-center gap-2"
          >
            <Loader2 v-if="auth.loading" class="size-4 animate-spin" aria-hidden="true" />
            <LogIn v-else class="size-4" aria-hidden="true" />
            <span>{{ auth.loading ? '正在验证凭证...' : '登录进入平台' }}</span>
          </button>

          <div class="flex items-center justify-between border-t border-subtle pt-3 text-xs text-muted">
            <span>演示账号：gamer / 123456</span>
            <button
              type="button"
              class="inline-flex items-center gap-1 rounded-xs px-2 py-1.5 sm:py-1 text-link hover:bg-link/10"
              @click="fillDemo"
            >
              <KeyRound class="size-3.5" aria-hidden="true" />
              填充演示账号
            </button>
          </div>

          <div class="md:hidden grid grid-cols-3 gap-1.5 pt-1 text-center text-[11px] text-secondary">
            <span class="rounded-xs border border-subtle bg-inset px-1.5 py-1.5">行情测帧</span>
            <span class="rounded-xs border border-subtle bg-inset px-1.5 py-1.5">攻略识图</span>
            <span class="rounded-xs border border-subtle bg-inset px-1.5 py-1.5">自营折扣</span>
          </div>
        </form>
      </div>
    </section>
  </main>
</template>
