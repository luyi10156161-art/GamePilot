import type { SSEEvent } from '@/types/api'

const TOKEN_KEY = 'gp_auth_token'
const USER_KEY = 'gp_auth_username'

let unauthorizedHandler: (() => void) | null = null

export function onUnauthorized(cb: () => void) {
  unauthorizedHandler = cb
}

export function getStoredToken(): string {
  return localStorage.getItem(TOKEN_KEY) || ''
}

export function getStoredUsername(): string {
  return localStorage.getItem(USER_KEY) || ''
}

export function saveAuthStorage(token: string, username: string) {
  localStorage.setItem(TOKEN_KEY, token)
  localStorage.setItem(USER_KEY, username)
}

export function clearAuthStorage() {
  localStorage.removeItem(TOKEN_KEY)
  localStorage.removeItem(USER_KEY)
}

export async function apiFetch<T>(
  path: string,
  init: RequestInit = {},
): Promise<T> {
  const token = getStoredToken()
  const headers = new Headers(init.headers || {})
  if (token) {
    headers.set('Authorization', `Bearer ${token}`)
  }
  if (init.body && !(init.body instanceof FormData) && !headers.has('Content-Type')) {
    headers.set('Content-Type', 'application/json')
  }

  const resp = await fetch(path, {
    ...init,
    headers,
  })

  if (resp.status === 401) {
    if (!path.includes('/api/login') && unauthorizedHandler) {
      unauthorizedHandler()
    }
    let detail = '登录状态已过期，请重新登录'
    try {
      const errJson = await resp.json()
      if (errJson?.detail) detail = String(errJson.detail)
    } catch {
      // ignore parse failure
    }
    throw new Error(detail)
  }

  if (!resp.ok) {
    let detail = `请求失败 (${resp.status})`
    try {
      const errJson = await resp.json()
      if (errJson?.detail) detail = String(errJson.detail)
    } catch {
      // ignore parse failure
    }
    throw new Error(detail)
  }

  return (await resp.json()) as T
}

export async function streamSSE(
  path: string,
  body: Record<string, unknown> | FormData,
  onEvent: (ev: SSEEvent) => void,
  signal?: AbortSignal,
): Promise<void> {
  const token = getStoredToken()
  const headers = new Headers()
  if (token) {
    headers.set('Authorization', `Bearer ${token}`)
  }
  const isForm = body instanceof FormData
  if (!isForm) {
    headers.set('Content-Type', 'application/json')
  }

  const resp = await fetch(path, {
    method: 'POST',
    headers,
    body: isForm ? body : JSON.stringify(body),
    signal,
  })

  if (resp.status === 401) {
    if (unauthorizedHandler) unauthorizedHandler()
    throw new Error('登录状态已过期，请重新输入账号密码')
  }

  if (!resp.ok || !resp.body) {
    let detail = `流式请求异常 (${resp.status})`
    try {
      const errJson = await resp.json()
      if (errJson?.detail) detail = String(errJson.detail)
    } catch {
      // ignore
    }
    throw new Error(detail)
  }

  const reader = resp.body.getReader()
  const decoder = new TextDecoder('utf-8')
  let buffer = ''

  while (true) {
    const { value, done } = await reader.read()
    if (done) break
    buffer += decoder.decode(value, { stream: true })
    const chunks = buffer.split('\n\n')
    buffer = chunks.pop() || ''

    for (const chunk of chunks) {
      const lines = chunk.split('\n')
      for (const line of lines) {
        const trimmed = line.trim()
        if (!trimmed.startsWith('data:')) continue
        const jsonStr = trimmed.slice(5).trim()
        if (!jsonStr) continue
        try {
          const parsed = JSON.parse(jsonStr) as SSEEvent
          onEvent(parsed)
        } catch {
          // ignore malformed SSE chunk
        }
      }
    }
  }
}
