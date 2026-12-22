export type AppViewTab = 'chat' | 'store' | 'orders'

export type ProductCategory = 'cdkey' | 'accelerator' | 'peripheral'

export type PlayerProfile = Record<string, string>

export interface ChatSession {
  id: string
  title: string
  message_count: number
  created_at: string
  updated_at: string
}

export interface TraceStep {
  step: string
  detail: string
  elapsed: number
}

export interface Product {
  id: number
  sku: string
  category: ProductCategory
  game_tag: string
  title: string
  subtitle?: string
  original_price: number
  sale_price: number
  stock?: number
  highlights?: string
  rating?: number
  cover_url?: string
}

export interface Order {
  id?: number
  order_no: string
  product_id: number
  sku?: string
  category?: ProductCategory
  game_tag?: string
  product_title: string
  amount: number
  status: string
  created_at: string
}

export interface ChatMessageMeta {
  traces?: TraceStep[]
  cards?: Product[]
  route_mode?: string
  has_image?: boolean
  image_name?: string
  vision_summary?: string
}

export interface ChatMessage {
  id: string | number
  session_id?: string
  role: 'user' | 'assistant'
  content: string
  created_at?: string
  meta?: ChatMessageMeta | null
  localImagePreview?: string
  streaming?: boolean
  errorText?: string
}

export type SSEEvent =
  | { type: 'session'; session: ChatSession }
  | { type: 'trace'; step: string; detail: string; elapsed: number }
  | { type: 'profile'; data: PlayerProfile; updated_keys?: string[] }
  | { type: 'token'; content: string }
  | { type: 'cards'; products: Product[] }
  | { type: 'done' }

export type ToastScope = AppViewTab | 'auth' | 'global'

export interface ToastItem {
  id: number
  message: string
  tone: 'info' | 'success' | 'error'
  scope: ToastScope
}
