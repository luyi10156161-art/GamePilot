import { computed, ref } from 'vue'
import { defineStore } from 'pinia'
import { apiFetch } from '@/api/client'
import type { Order, Product } from '@/types/api'
import { useToastStore } from './toast'

export const useStorefrontStore = defineStore('storefront', () => {
  const products = ref<Product[]>([])
  const orders = ref<Order[]>([])
  const loadingProducts = ref(false)
  const loadingOrders = ref(false)
  const errorProducts = ref('')
  const errorOrders = ref('')

  const categoryFilter = ref<string>('')
  const gameFilter = ref<string>('')
  const keyword = ref<string>('')

  const pendingProduct = ref<Product | null>(null)
  const completedOrder = ref<Order | null>(null)
  const placingOrder = ref(false)
  const orderError = ref('')

  const totalSpent = computed(() =>
    orders.value.reduce((sum, item) => sum + Number(item.amount || 0), 0),
  )

  async function fetchProducts() {
    loadingProducts.value = true
    errorProducts.value = ''
    try {
      const params = new URLSearchParams()
      if (categoryFilter.value) params.set('category', categoryFilter.value)
      if (gameFilter.value) params.set('game_name', gameFilter.value)
      if (keyword.value.trim()) params.set('keyword', keyword.value.trim())
      const qs = params.toString()
      const res = await apiFetch<{ count: number; products: Product[] }>(
        `/api/products${qs ? `?${qs}` : ''}`,
      )
      products.value = res.products || []
    } catch (err) {
      errorProducts.value = err instanceof Error ? err.message : '加载自营商品失败'
    } finally {
      loadingProducts.value = false
    }
  }

  async function fetchOrders() {
    loadingOrders.value = true
    errorOrders.value = ''
    try {
      const res = await apiFetch<{ count: number; orders: Order[] }>('/api/orders')
      orders.value = res.orders || []
    } catch (err) {
      errorOrders.value = err instanceof Error ? err.message : '加载订单记录失败'
    } finally {
      loadingOrders.value = false
    }
  }

  function resetFilters() {
    categoryFilter.value = ''
    gameFilter.value = ''
    keyword.value = ''
    fetchProducts()
  }

  function openPurchaseDialog(product: Product) {
    pendingProduct.value = product
    completedOrder.value = null
    orderError.value = ''
  }

  function closePurchaseDialog() {
    pendingProduct.value = null
    completedOrder.value = null
    orderError.value = ''
  }

  async function confirmPurchase(): Promise<boolean> {
    if (!pendingProduct.value || placingOrder.value) return false
    placingOrder.value = true
    orderError.value = ''
    const toast = useToastStore()
    try {
      const res = await apiFetch<{ success: boolean; order: Order }>('/api/orders', {
        method: 'POST',
        body: JSON.stringify({ product_id: pendingProduct.value.id }),
      })
      completedOrder.value = res.order
      // Optimistically decrement stock in loaded products list
      products.value = products.value.map((p) =>
        p.id === pendingProduct.value?.id && typeof p.stock === 'number' && p.stock > 0
          ? { ...p, stock: p.stock - 1 }
          : p,
      )
      await fetchOrders()
      toast.push(`模拟下单完成：${res.order.order_no}`, 'success', 'orders')
      return true
    } catch (err) {
      orderError.value = err instanceof Error ? err.message : '模拟下单失败，请稍后重试'
      return false
    } finally {
      placingOrder.value = false
    }
  }

  function resetLocal() {
    products.value = []
    orders.value = []
    pendingProduct.value = null
    completedOrder.value = null
    errorProducts.value = ''
    errorOrders.value = ''
  }

  return {
    products,
    orders,
    loadingProducts,
    loadingOrders,
    errorProducts,
    errorOrders,
    categoryFilter,
    gameFilter,
    keyword,
    pendingProduct,
    completedOrder,
    placingOrder,
    orderError,
    totalSpent,
    fetchProducts,
    fetchOrders,
    resetFilters,
    openPurchaseDialog,
    closePurchaseDialog,
    confirmPurchase,
    resetLocal,
  }
})
