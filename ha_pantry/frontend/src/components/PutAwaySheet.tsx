import { useState } from 'react'
import type { Area, PutAwayEntry, ShoppingItemRef } from '../api/client'
import { usePutAway, useShoppingItems, useShoppingLists } from '../hooks/usePantry'
import { formatAmount, parseAmount, splitQuantity, todayIso } from '../lib/format'
import Sheet from './Sheet'

interface Row {
  include: boolean
  name: string
  quantity: string
  unit: string
  areaId: number
  bestBefore: string
}

const LAST_AREA_KEY = 'pantry.lastPutAwayArea'
const inputClass =
  'rounded-lg border border-gray-200 px-2 py-1.5 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-400'

function toRow(item: ShoppingItemRef, areaId: number): Row {
  const { amount, unit } = splitQuantity(item.quantity)
  return { include: true, name: item.name, quantity: formatAmount(amount), unit: unit ?? '', areaId, bestBefore: '' }
}

function PutAwayRows({
  items,
  areas,
  onDone,
}: {
  items: ShoppingItemRef[]
  areas: Area[]
  onDone: (message: string) => void
}) {
  const putAway = usePutAway()
  const stored = Number(localStorage.getItem(LAST_AREA_KEY))
  const defaultArea = areas.some((a) => a.id === stored) ? stored : areas[0].id
  const [rows, setRows] = useState<Row[]>(() => items.map((i) => toRow(i, defaultArea)))
  const [error, setError] = useState<string | null>(null)

  const selected = rows.map((r, i) => ({ row: r, item: items[i] })).filter(({ row }) => row.include)
  const valid = selected.every(({ row }) => row.name.trim() && (parseAmount(row.quantity) ?? 0) > 0)

  function patch(idx: number, change: Partial<Row>) {
    setRows((prev) => prev.map((r, i) => (i === idx ? { ...r, ...change } : r)))
  }

  function submit() {
    const freezers = new Set(areas.filter((a) => a.is_freezer).map((a) => a.id))
    const entries: PutAwayEntry[] = selected.map(({ row, item }) => ({
      shopping_item_id: item.id,
      name: row.name.trim(),
      area_id: row.areaId,
      quantity: parseAmount(row.quantity) ?? 1,
      unit: row.unit.trim() || null,
      best_before: row.bestBefore || null,
      frozen_on: freezers.has(row.areaId) ? todayIso() : null,
    }))
    localStorage.setItem(LAST_AREA_KEY, String(selected[selected.length - 1].row.areaId))
    putAway.mutate(entries, {
      onSuccess: (result) =>
        onDone(
          result.list_errors > 0
            ? `${entries.length} eingeräumt, ${result.list_errors} konnten nicht von der Liste entfernt werden.`
            : `${entries.length} Artikel eingeräumt.`,
        ),
      onError: () => setError('Einräumen fehlgeschlagen.'),
    })
  }

  return (
    <>
      <ul className="flex flex-col divide-y divide-gray-100 px-4">
        {rows.map((row, idx) => (
          <li key={items[idx].id} className={`py-2 flex flex-col gap-1.5 ${row.include ? '' : 'opacity-40'}`}>
            <div className="flex gap-2 items-center">
              <input
                type="checkbox"
                checked={row.include}
                onChange={(e) => patch(idx, { include: e.target.checked })}
                aria-label="Einräumen"
                className="w-5 h-5 accent-indigo-500 flex-shrink-0"
              />
              <input value={row.name} onChange={(e) => patch(idx, { name: e.target.value })} maxLength={200} className={`flex-1 min-w-0 ${inputClass}`} />
              <input value={row.quantity} onChange={(e) => patch(idx, { quantity: e.target.value })} inputMode="decimal" aria-label="Menge" className={`w-14 ${inputClass}`} />
              <input value={row.unit} onChange={(e) => patch(idx, { unit: e.target.value })} placeholder="Einh." maxLength={30} aria-label="Einheit" className={`w-16 ${inputClass}`} />
            </div>
            <div className="flex gap-2 items-center pl-7">
              <select value={row.areaId} onChange={(e) => patch(idx, { areaId: Number(e.target.value) })} className={`flex-1 min-w-0 ${inputClass}`}>
                {areas.map((a) => (
                  <option key={a.id} value={a.id}>
                    {a.is_freezer ? '❄ ' : ''}
                    {a.name}
                  </option>
                ))}
              </select>
              <input
                type="date"
                value={row.bestBefore}
                onChange={(e) => patch(idx, { bestBefore: e.target.value })}
                aria-label="Haltbar bis"
                title="Haltbar bis (MHD)"
                className={`w-36 ${inputClass}`}
              />
            </div>
          </li>
        ))}
      </ul>
      {error && <p className="px-4 pb-2 text-sm text-red-500">{error}</p>}
      <div className="sticky bottom-0 bg-white border-t border-gray-100 px-4 py-3 flex justify-end">
        <button
          onClick={submit}
          disabled={putAway.isPending || selected.length === 0 || !valid}
          className="px-4 py-2 rounded-lg bg-indigo-500 text-white text-sm font-medium hover:bg-indigo-600 disabled:opacity-50"
        >
          {putAway.isPending ? '…' : `${selected.length} einräumen`}
        </button>
      </div>
    </>
  )
}

export default function PutAwaySheet({
  areas,
  onClose,
  onDone,
}: {
  areas: Area[]
  onClose: () => void
  onDone: (message: string) => void
}) {
  const lists = useShoppingLists(true)
  const [listId, setListId] = useState<number | undefined>(undefined)
  const [onlyChecked, setOnlyChecked] = useState(true)
  const activeListId = listId ?? lists.data?.[0]?.id
  const items = useShoppingItems(activeListId, onlyChecked)

  return (
    <Sheet title="Einkauf einräumen" onClose={onClose} wide>
      {lists.isError ? (
        <p className="p-6 text-sm text-center text-gray-500">Die Shopping List ist nicht erreichbar.</p>
      ) : (
        <>
          <div className="flex gap-2 items-center p-4">
            <select
              value={activeListId ?? ''}
              onChange={(e) => setListId(Number(e.target.value))}
              className={`flex-1 min-w-0 ${inputClass}`}
              aria-label="Einkaufsliste"
            >
              {lists.data?.map((l) => (
                <option key={l.id} value={l.id}>
                  {l.name}
                </option>
              ))}
            </select>
            <label className="flex items-center gap-1.5 text-sm text-gray-600 whitespace-nowrap">
              <input type="checkbox" checked={onlyChecked} onChange={(e) => setOnlyChecked(e.target.checked)} className="accent-indigo-500" />
              nur abgehakte
            </label>
          </div>
          {items.isLoading || lists.isLoading ? (
            <p className="p-6 text-sm text-center text-gray-400">Laden…</p>
          ) : items.isError ? (
            <p className="p-6 text-sm text-center text-gray-500">Die Shopping List ist nicht erreichbar.</p>
          ) : !items.data?.length ? (
            <p className="p-6 text-sm text-center text-gray-400">
              {onlyChecked ? 'Keine abgehakten Artikel auf dieser Liste.' : 'Die Liste ist leer.'}
            </p>
          ) : areas.length === 0 ? (
            <p className="p-6 text-sm text-center text-gray-400">Lege zuerst einen Bereich an.</p>
          ) : (
            <PutAwayRows
              key={`${activeListId}-${onlyChecked}`}
              items={items.data}
              areas={areas}
              onDone={onDone}
            />
          )}
        </>
      )}
    </Sheet>
  )
}
