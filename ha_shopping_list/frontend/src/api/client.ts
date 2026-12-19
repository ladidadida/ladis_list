// API base URL – reads the HA Ingress path injected into index.html at runtime.
const meta = document.querySelector<HTMLMetaElement>('meta[name="ingress-path"]')
const BASE = (meta?.content ?? '').replace(/\/$/, '')

export const API_BASE = `${BASE}/api/v1`

// ─── Types ────────────────────────────────────────────────────────────────────

export interface ShoppingList {
  id: number
  name: string
  sort_order: number
}

export interface ShoppingListCreate {
  name: string
  sort_order?: number
}

export interface Category {
  id: number
  name: string
  sort_order: number
}

export interface Item {
  id: number
  name: string
  quantity: string | null
  checked: boolean
  category_id: number | null
  list_id: number | null
  marker_ids: number[]
}

export interface ItemCreate {
  name: string
  quantity?: string | null
  category_id?: number | null
  list_id?: number | null
  marker_ids?: number[]
}

export interface ItemUpdate {
  name?: string
  quantity?: string | null
  checked?: boolean
  category_id?: number | null
  list_id?: number | null
  marker_ids?: number[]
}

export interface CategoryCreate {
  name: string
  sort_order?: number
}

export interface CategoryReorderItem {
  id: number
  sort_order: number
}

export interface Marker {
  id: number
  name: string
  short: string
  color: string
  sort_order: number
}

export interface MarkerCreate {
  name: string
  short: string
  color?: string
  sort_order?: number
}

export type MarkerUpdate = Partial<MarkerCreate>

export interface Suggestion {
  id: number
  name: string
  category_id: number | null
  use_count: number
}

export type ImportFormat = 'text' | 'csv'

export interface ImportRow {
  name: string
  quantity: string | null
  category_id: number | null
  marker_ids: number[]
  unknown_category: string | null
}

// ─── Fetch helpers ────────────────────────────────────────────────────────────

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: { 'Content-Type': 'application/json', ...init?.headers },
    ...init,
  })
  if (!res.ok) {
    const text = await res.text().catch(() => res.statusText)
    throw new Error(`${res.status}: ${text}`)
  }
  if (res.status === 204) return undefined as T
  return res.json() as Promise<T>
}

// ─── Shopping Lists ───────────────────────────────────────────────────────────

export const fetchLists = () => request<ShoppingList[]>('/lists')

export const createList = (data: ShoppingListCreate) =>
  request<ShoppingList>('/lists', { method: 'POST', body: JSON.stringify(data) })

export const deleteList = (id: number) =>
  request<void>(`/lists/${id}`, { method: 'DELETE' })

// ─── Categories ───────────────────────────────────────────────────────────────

export const fetchCategories = () => request<Category[]>('/categories')

export const createCategory = (data: CategoryCreate) =>
  request<Category>('/categories', { method: 'POST', body: JSON.stringify(data) })

export const deleteCategory = (id: number) =>
  request<void>(`/categories/${id}`, { method: 'DELETE' })

export const reorderCategories = (items: CategoryReorderItem[]) =>
  request<void>('/categories/reorder', { method: 'PATCH', body: JSON.stringify(items) })

// ─── Items ────────────────────────────────────────────────────────────────────

export const fetchItems = (listId?: number) =>
  request<Item[]>(listId !== undefined ? `/items?list_id=${listId}` : '/items')

export const createItem = (data: ItemCreate) =>
  request<Item>('/items', { method: 'POST', body: JSON.stringify(data) })

export const updateItem = (id: number, data: ItemUpdate) =>
  request<Item>(`/items/${id}`, { method: 'PATCH', body: JSON.stringify(data) })

export const deleteItem = (id: number) =>
  request<void>(`/items/${id}`, { method: 'DELETE' })

export const deleteCheckedItems = (listId?: number) =>
  request<void>(
    listId !== undefined ? `/items?checked=true&list_id=${listId}` : '/items?checked=true',
    { method: 'DELETE' },
  )

export const createItemsBulk = (listId: number | undefined, items: ItemCreate[]) =>
  request<Item[]>('/items/bulk', {
    method: 'POST',
    body: JSON.stringify({ list_id: listId ?? null, items }),
  })

// ─── Markers ──────────────────────────────────────────────────────────────────

export const fetchMarkers = () => request<Marker[]>('/markers')

export const createMarker = (data: MarkerCreate) =>
  request<Marker>('/markers', { method: 'POST', body: JSON.stringify(data) })

export const updateMarker = (id: number, data: MarkerUpdate) =>
  request<Marker>(`/markers/${id}`, { method: 'PATCH', body: JSON.stringify(data) })

export const deleteMarker = (id: number) =>
  request<void>(`/markers/${id}`, { method: 'DELETE' })

// ─── Suggestions ──────────────────────────────────────────────────────────────

export const fetchSuggestions = (q: string) =>
  request<Suggestion[]>(`/suggestions?q=${encodeURIComponent(q)}`)

export const deleteSuggestion = (id: number) =>
  request<void>(`/suggestions/${id}`, { method: 'DELETE' })

// ─── Import ───────────────────────────────────────────────────────────────────

export const previewImport = (format: ImportFormat, content: string) =>
  request<ImportRow[]>('/import/preview', {
    method: 'POST',
    body: JSON.stringify({ format, content }),
  })
