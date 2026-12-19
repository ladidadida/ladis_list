import { useState } from 'react'
import { useCreateItem, useDeleteSuggestion, useMarkers, useSuggestions } from '../hooks/useShoppingList'
import type { Category, ItemCreate, Suggestion } from '../api/client'
import { MarkerPicker } from './Markers'

interface Props {
  categories: Category[]
  listId: number | undefined
}

export default function AddItemForm({ categories, listId }: Props) {
  const [name, setName] = useState('')
  const [quantity, setQuantity] = useState('')
  const [categoryId, setCategoryId] = useState<number | null>(null)
  const [markerIds, setMarkerIds] = useState<number[]>([])
  const [showSuggestions, setShowSuggestions] = useState(false)
  const [highlight, setHighlight] = useState(-1)
  const createItem = useCreateItem(listId)
  const deleteSuggestion = useDeleteSuggestion()
  const { data: markers = [] } = useMarkers()
  const { data: suggestions = [] } = useSuggestions(name)

  const trimmed = name.trim()
  const visibleSuggestions =
    trimmed.length > 0
      ? suggestions.filter((s) => s.name.toLocaleLowerCase() !== trimmed.toLocaleLowerCase())
      : []
  const open = showSuggestions && visibleSuggestions.length > 0
  const categoryNames = new Map(categories.map((c) => [c.id, c.name]))

  function pickSuggestion(s: Suggestion) {
    setName(s.name)
    if (s.category_id !== null && categoryNames.has(s.category_id)) setCategoryId(s.category_id)
    setShowSuggestions(false)
    setHighlight(-1)
  }

  function handleSubmit(e: React.FormEvent) {
    e.preventDefault()
    if (!trimmed) return
    const data: ItemCreate = {
      name: trimmed,
      quantity: quantity.trim() || undefined,
      marker_ids: markerIds,
    }
    if (categoryId !== null) data.category_id = categoryId
    createItem.mutate(data, {
      onSuccess: () => {
        setName('')
        setQuantity('')
        setCategoryId(null)
        setMarkerIds([])
        setShowSuggestions(false)
      },
    })
  }

  function handleKeyDown(e: React.KeyboardEvent<HTMLInputElement>) {
    if (!open) return
    if (e.key === 'ArrowDown') {
      e.preventDefault()
      setHighlight((h) => (h + 1) % visibleSuggestions.length)
    } else if (e.key === 'ArrowUp') {
      e.preventDefault()
      setHighlight((h) => (h <= 0 ? visibleSuggestions.length - 1 : h - 1))
    } else if (e.key === 'Enter' && highlight >= 0) {
      e.preventDefault()
      pickSuggestion(visibleSuggestions[highlight])
    } else if (e.key === 'Escape') {
      setShowSuggestions(false)
    }
  }

  return (
    <form
      onSubmit={handleSubmit}
      className="flex flex-col gap-2 p-4 bg-white rounded-xl shadow-sm border border-gray-100"
    >
      <div className="flex gap-2">
        <div className="relative flex-1">
          <input
            type="text"
            value={name}
            onChange={(e) => {
              setName(e.target.value)
              setShowSuggestions(true)
              setHighlight(-1)
            }}
            onKeyDown={handleKeyDown}
            onFocus={() => setShowSuggestions(true)}
            onBlur={() => setShowSuggestions(false)}
            placeholder="Artikel hinzufügen…"
            autoComplete="off"
            role="combobox"
            aria-expanded={open}
            aria-controls="item-suggestions"
            required
            className="w-full rounded-lg border border-gray-200 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-400"
          />
          {open && (
            <ul
              id="item-suggestions"
              role="listbox"
              className="absolute left-0 right-0 top-full mt-1 z-20 bg-white border border-gray-100 rounded-lg shadow-lg overflow-hidden"
            >
              {visibleSuggestions.map((s, idx) => (
                <li
                  key={s.id}
                  role="option"
                  aria-selected={idx === highlight}
                  onMouseDown={(e) => {
                    e.preventDefault()
                    pickSuggestion(s)
                  }}
                  className={`flex items-center gap-2 pl-3 pr-1 text-sm cursor-pointer ${idx === highlight ? 'bg-indigo-50' : 'hover:bg-gray-50'}`}
                >
                  <span className="flex-1 py-2.5 text-gray-800">{s.name}</span>
                  {s.category_id !== null && categoryNames.has(s.category_id) && (
                    <span className="text-xs text-gray-400 truncate">
                      {categoryNames.get(s.category_id)}
                    </span>
                  )}
                  <button
                    type="button"
                    onMouseDown={(e) => {
                      e.preventDefault()
                      e.stopPropagation()
                      deleteSuggestion.mutate(s.id)
                    }}
                    aria-label={`Vorschlag ${s.name} vergessen`}
                    title="Vorschlag vergessen"
                    className="w-9 h-9 flex items-center justify-center text-gray-300 hover:text-red-400 rounded"
                  >
                    ✕
                  </button>
                </li>
              ))}
            </ul>
          )}
        </div>
        <input
          type="text"
          value={quantity}
          onChange={(e) => setQuantity(e.target.value)}
          placeholder="Menge"
          className="w-24 rounded-lg border border-gray-200 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-400"
        />
      </div>
      <MarkerPicker markers={markers} selected={markerIds} onChange={setMarkerIds} />
      <div className="flex gap-2">
        <select
          value={categoryId ?? ''}
          onChange={(e) => setCategoryId(e.target.value ? Number(e.target.value) : null)}
          className="flex-1 rounded-lg border border-gray-200 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-400 text-gray-500"
        >
          <option value="">Kategorie automatisch</option>
          {categories.map((c) => (
            <option key={c.id} value={c.id}>
              {c.name}
            </option>
          ))}
        </select>
        <button
          type="submit"
          disabled={createItem.isPending}
          className="px-5 py-2 rounded-lg bg-indigo-500 text-white text-sm font-medium hover:bg-indigo-600 active:bg-indigo-700 disabled:opacity-50 transition-colors"
        >
          {createItem.isPending ? '…' : 'Hinzufügen'}
        </button>
      </div>
    </form>
  )
}
