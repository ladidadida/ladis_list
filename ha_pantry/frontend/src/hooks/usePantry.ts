import { useEffect, useState } from 'react'
import { keepPreviousData, useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import {
  adjustStock,
  createArea,
  createStock,
  createStockBulk,
  deleteArea,
  deleteStock,
  fetchAreas,
  fetchShoppingItems,
  fetchShoppingLists,
  fetchShoppingStatus,
  fetchStock,
  fetchSuggestions,
  lookupBarcode,
  putAway,
  reorderAreas,
  saveBarcode,
  stockToShopping,
  updateArea,
  updateStock,
  type AreaCreate,
  type AreaUpdate,
  type BarcodeSave,
  type PutAwayEntry,
  type StockCreate,
  type StockItem,
  type StockUpdate,
} from '../api/client'

export const AREAS_KEY = ['areas'] as const
export const STOCK_KEY = ['stock'] as const
const SHOPPING_KEY = ['shopping'] as const

// ─── Areas ────────────────────────────────────────────────────────────────────

export function useAreas() {
  return useQuery({ queryKey: AREAS_KEY, queryFn: fetchAreas })
}

export function useCreateArea() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (data: AreaCreate) => createArea(data),
    onSuccess: () => qc.invalidateQueries({ queryKey: AREAS_KEY }),
  })
}

export function useUpdateArea() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: ({ id, data }: { id: number; data: AreaUpdate }) => updateArea(id, data),
    onSuccess: () => qc.invalidateQueries({ queryKey: AREAS_KEY }),
  })
}

export function useDeleteArea() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (id: number) => deleteArea(id),
    onSuccess: () => qc.invalidateQueries({ queryKey: AREAS_KEY }),
  })
}

export function useReorderAreas() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (items: { id: number; sort_order: number }[]) => reorderAreas(items),
    onSettled: () => qc.invalidateQueries({ queryKey: AREAS_KEY }),
  })
}

// ─── Stock ────────────────────────────────────────────────────────────────────

export function useStock() {
  return useQuery({ queryKey: STOCK_KEY, queryFn: fetchStock })
}

export function useCreateStock() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (data: StockCreate) => createStock(data),
    onSuccess: () => qc.invalidateQueries({ queryKey: STOCK_KEY }),
  })
}

export function useUpdateStock() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: ({ id, data }: { id: number; data: StockUpdate }) => updateStock(id, data),
    onSuccess: () => qc.invalidateQueries({ queryKey: STOCK_KEY }),
  })
}

export function useAdjustStock() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: ({ id, delta }: { id: number; delta: number }) => adjustStock(id, delta),
    onMutate: async ({ id, delta }) => {
      await qc.cancelQueries({ queryKey: STOCK_KEY })
      const previous = qc.getQueryData<StockItem[]>(STOCK_KEY)
      qc.setQueryData<StockItem[]>(STOCK_KEY, (old) =>
        old?.map((i) => {
          if (i.id !== id) return i
          const quantity = Math.max(i.quantity + delta, 0)
          return {
            ...i,
            quantity,
            needs_restock: i.min_quantity !== null && quantity < i.min_quantity,
          }
        }),
      )
      return { previous }
    },
    onError: (_err, _vars, ctx) => {
      if (ctx?.previous) qc.setQueryData(STOCK_KEY, ctx.previous)
    },
    onSettled: () => qc.invalidateQueries({ queryKey: STOCK_KEY }),
  })
}

export function useDeleteStock() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (id: number) => deleteStock(id),
    onSuccess: () => qc.invalidateQueries({ queryKey: STOCK_KEY }),
  })
}

export function useToShopping() {
  return useMutation({
    mutationFn: ({ id, listId, quantity }: { id: number; listId: number | null; quantity: string | null }) =>
      stockToShopping(id, listId, quantity),
  })
}

// ─── Shopping List bridge ─────────────────────────────────────────────────────

export function useShoppingStatus() {
  return useQuery({
    queryKey: [...SHOPPING_KEY, 'status'],
    queryFn: fetchShoppingStatus,
    staleTime: 60_000,
  })
}

export function useShoppingLists(enabled: boolean) {
  return useQuery({
    queryKey: [...SHOPPING_KEY, 'lists'],
    queryFn: fetchShoppingLists,
    enabled,
    retry: false,
  })
}

export function useShoppingItems(listId: number | undefined, onlyChecked: boolean) {
  return useQuery({
    queryKey: [...SHOPPING_KEY, 'items', listId, onlyChecked],
    queryFn: () => fetchShoppingItems(listId!, onlyChecked),
    enabled: listId !== undefined,
    retry: false,
    gcTime: 0,
    refetchOnWindowFocus: false,
  })
}

export function usePutAway() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (entries: PutAwayEntry[]) => putAway(entries),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: STOCK_KEY })
      qc.invalidateQueries({ queryKey: SHOPPING_KEY })
    },
  })
}

function useDebouncedValue<T>(value: T, delayMs: number): T {
  const [debounced, setDebounced] = useState(value)
  useEffect(() => {
    const timer = setTimeout(() => setDebounced(value), delayMs)
    return () => clearTimeout(timer)
  }, [value, delayMs])
  return debounced
}

export function useSuggestions(query: string) {
  const q = useDebouncedValue(query.trim(), 150)
  return useQuery({
    queryKey: ['suggestions', q],
    queryFn: () => fetchSuggestions(q),
    enabled: q.length > 0,
    placeholderData: keepPreviousData,
    staleTime: 30_000,
  })
}

export function useCreateStockBulk() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (items: StockCreate[]) => createStockBulk(items),
    onSuccess: () => qc.invalidateQueries({ queryKey: STOCK_KEY }),
  })
}

export function useBarcodeLookup(code: string | null) {
  return useQuery({
    queryKey: ['barcode', code],
    queryFn: () => lookupBarcode(code!),
    enabled: code !== null,
    gcTime: 0,
    retry: false,
  })
}

export function useSaveBarcode() {
  return useMutation({ mutationFn: (data: BarcodeSave) => saveBarcode(data) })
}
