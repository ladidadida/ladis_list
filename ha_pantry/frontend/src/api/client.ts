// API base URL – reads the HA Ingress path injected into index.html at runtime.
const meta = document.querySelector<HTMLMetaElement>('meta[name="ingress-path"]')
const BASE = (meta?.content ?? '').replace(/\/$/, '')

export const API_BASE = `${BASE}/api/v1`

// ─── Types ────────────────────────────────────────────────────────────────────

export interface Area {
  id: number
  name: string
  is_freezer: boolean
  sort_order: number
}

export interface AreaCreate {
  name: string
  is_freezer?: boolean
  sort_order?: number
}

export type AreaUpdate = Partial<AreaCreate>

export interface StockItem {
  id: number
  name: string
  area_id: number
  quantity: number
  unit: string | null
  best_before: string | null
  frozen_on: string | null
  min_quantity: number | null
  note: string | null
  updated_at: string
  needs_restock: boolean
}

export interface StockCreate {
  name: string
  area_id: number
  quantity?: number
  unit?: string | null
  best_before?: string | null
  frozen_on?: string | null
  min_quantity?: number | null
  note?: string | null
}

export type StockUpdate = Partial<StockCreate>

export interface ShoppingStatus {
  available: boolean
  url: string
}

export interface ShoppingListRef {
  id: number
  name: string
}

export interface ShoppingItemRef {
  id: number
  name: string
  quantity: string | null
  checked: boolean
  list_id: number | null
}

export interface ShoppingAddResult {
  added: boolean
  item: ShoppingItemRef
}

export interface PutAwayEntry {
  shopping_item_id: number | null
  name: string
  area_id: number
  quantity: number
  unit: string | null
  best_before: string | null
  frozen_on: string | null
}

export interface PutAwayResult {
  stored: StockItem[]
  removed_from_list: number
  list_errors: number
}

export interface Suggestion {
  name: string
  source: 'stock' | 'shopping'
}

export type ImportFormat = 'text' | 'csv'

export interface ImportRow {
  name: string
  quantity: number
  unit: string | null
  area_id: number | null
  unknown_area: string | null
  best_before: string | null
  frozen_on: string | null
  min_quantity: number | null
  note: string | null
}

export interface ScanResult {
  code: string
  name: string | null
  unit: string | null
  area_id: number | null
  source: 'local' | 'openfoodfacts' | null
  brand: string | null
  package: string | null
  stock: StockItem[]
}

export interface BarcodeSave {
  code: string
  name: string
  unit: string | null
  area_id: number | null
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

const json = (method: string, body: unknown): RequestInit => ({ method, body: JSON.stringify(body) })

// ─── Areas ────────────────────────────────────────────────────────────────────

export const fetchAreas = () => request<Area[]>('/areas')
export const createArea = (data: AreaCreate) => request<Area>('/areas', json('POST', data))
export const updateArea = (id: number, data: AreaUpdate) =>
  request<Area>(`/areas/${id}`, json('PATCH', data))
export const deleteArea = (id: number) => request<void>(`/areas/${id}`, { method: 'DELETE' })
export const reorderAreas = (items: { id: number; sort_order: number }[]) =>
  request<void>('/areas/reorder', json('PATCH', items))

// ─── Stock ────────────────────────────────────────────────────────────────────

export const fetchStock = () => request<StockItem[]>('/stock')
export const createStock = (data: StockCreate) => request<StockItem>('/stock', json('POST', data))
export const updateStock = (id: number, data: StockUpdate) =>
  request<StockItem>(`/stock/${id}`, json('PATCH', data))
export const adjustStock = (id: number, delta: number) =>
  request<StockItem>(`/stock/${id}/adjust`, json('POST', { delta }))
export const deleteStock = (id: number) => request<void>(`/stock/${id}`, { method: 'DELETE' })
export const stockToShopping = (id: number, listId: number | null, quantity: string | null) =>
  request<ShoppingAddResult>(
    `/stock/${id}/to-shopping`,
    json('POST', { list_id: listId, quantity }),
  )

// ─── Shopping List bridge ─────────────────────────────────────────────────────

export const fetchShoppingStatus = () => request<ShoppingStatus>('/shopping/status')
export const fetchShoppingLists = () => request<ShoppingListRef[]>('/shopping/lists')
export const fetchShoppingItems = (listId: number, onlyChecked: boolean) =>
  request<ShoppingItemRef[]>(
    `/shopping/items?list_id=${listId}${onlyChecked ? '&checked=true' : ''}`,
  )
export const putAway = (entries: PutAwayEntry[]) =>
  request<PutAwayResult>('/shopping/put-away', json('POST', { entries }))

export const fetchSuggestions = (q: string) =>
  request<Suggestion[]>(`/suggestions?q=${encodeURIComponent(q)}`)

// ─── Import ───────────────────────────────────────────────────────────────────

export const previewImport = (format: ImportFormat, content: string, defaultAreaId: number | null) =>
  request<ImportRow[]>('/import/preview', json('POST', { format, content, default_area_id: defaultAreaId }))

export const createStockBulk = (items: StockCreate[]) =>
  request<StockItem[]>('/stock/bulk', json('POST', { items }))

// ─── Barcodes ─────────────────────────────────────────────────────────────────

export const lookupBarcode = (code: string) =>
  request<ScanResult>(`/barcodes/lookup?code=${encodeURIComponent(code)}`)

export const saveBarcode = (data: BarcodeSave) => request<unknown>('/barcodes', json('PUT', data))
