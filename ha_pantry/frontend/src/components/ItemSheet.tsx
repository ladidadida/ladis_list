import { useState } from 'react'
import type { Area, StockCreate, StockItem } from '../api/client'
import { useCreateStock, useDeleteStock, useSaveBarcode, useUpdateStock } from '../hooks/usePantry'
import { formatAmount, parseAmount, todayIso } from '../lib/format'
import NameInput from './NameInput'
import type { StorePrefill } from './ScanResultSheet'
import Sheet from './Sheet'

interface Props {
  item: StockItem | null
  areas: Area[]
  defaultAreaId: number | undefined
  prefill?: StorePrefill
  shoppingAvailable: boolean
  onToShopping: (item: StockItem) => void
  onClose: () => void
}

const inputClass =
  'w-full rounded-lg border border-gray-200 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-400'
const labelClass = 'flex flex-col gap-1 text-xs text-gray-500'

export default function ItemSheet({ item, areas, defaultAreaId, prefill, shoppingAvailable, onToShopping, onClose }: Props) {
  const create = useCreateStock()
  const update = useUpdateStock()
  const remove = useDeleteStock()
  const saveBarcode = useSaveBarcode()

  const prefillArea = areas.find((a) => a.id === prefill?.area_id)?.id
  const initialArea = item?.area_id ?? prefillArea ?? defaultAreaId ?? areas[0]?.id
  const isFreezer = (id: number | undefined) => areas.find((a) => a.id === id)?.is_freezer ?? false

  const [name, setName] = useState(item?.name ?? prefill?.name ?? '')
  const [areaId, setAreaId] = useState<number | undefined>(initialArea)
  const [quantity, setQuantity] = useState(item ? formatAmount(item.quantity) : '1')
  const [unit, setUnit] = useState(item?.unit ?? prefill?.unit ?? '')
  const [bestBefore, setBestBefore] = useState(item?.best_before ?? '')
  const [frozenOn, setFrozenOn] = useState(item?.frozen_on ?? (isFreezer(initialArea) ? todayIso() : ''))
  const [minQuantity, setMinQuantity] = useState(item?.min_quantity != null ? formatAmount(item.min_quantity) : '')
  const [note, setNote] = useState(item?.note ?? '')
  const [error, setError] = useState<string | null>(null)

  const amount = parseAmount(quantity)
  const minAmount = minQuantity.trim() ? parseAmount(minQuantity) : null
  const valid = name.trim() && areaId !== undefined && amount !== null && (minQuantity.trim() === '' || minAmount !== null)
  const pending = create.isPending || update.isPending

  function changeArea(id: number) {
    if (!item && !frozenOn && isFreezer(id)) setFrozenOn(todayIso())
    if (!item && frozenOn === todayIso() && !isFreezer(id)) setFrozenOn('')
    setAreaId(id)
  }

  function handleSubmit(e: React.FormEvent) {
    e.preventDefault()
    if (!valid || areaId === undefined || amount === null) return
    const data: StockCreate = {
      name: name.trim(),
      area_id: areaId,
      quantity: amount,
      unit: unit.trim() || null,
      best_before: bestBefore || null,
      frozen_on: frozenOn || null,
      min_quantity: minAmount,
      note: note.trim() || null,
    }
    const onError = () => setError('Speichern fehlgeschlagen.')
    if (item) {
      update.mutate({ id: item.id, data }, { onSuccess: onClose, onError })
      return
    }
    create.mutate(data, {
      onSuccess: () => {
        if (prefill?.barcode) {
          saveBarcode.mutate({ code: prefill.barcode, name: data.name, unit: data.unit ?? null, area_id: data.area_id })
        }
        onClose()
      },
      onError,
    })
  }

  return (
    <Sheet title={item ? 'Artikel bearbeiten' : 'Ins Lager legen'} onClose={onClose}>
      <form onSubmit={handleSubmit} className="flex flex-col gap-3 p-4">
        <NameInput value={name} onChange={setName} autoFocus={!item && !prefill} />
        <label className={labelClass}>
          Bereich
          <select value={areaId ?? ''} onChange={(e) => changeArea(Number(e.target.value))} className={inputClass}>
            {areas.map((a) => (
              <option key={a.id} value={a.id}>
                {a.is_freezer ? '❄ ' : ''}
                {a.name}
              </option>
            ))}
          </select>
        </label>
        <div className="grid grid-cols-2 gap-2">
          <label className={labelClass}>
            Menge
            <input value={quantity} onChange={(e) => setQuantity(e.target.value)} inputMode="decimal" className={inputClass} />
          </label>
          <label className={labelClass}>
            Einheit
            <input value={unit} onChange={(e) => setUnit(e.target.value)} placeholder="Stück" maxLength={30} className={inputClass} />
          </label>
          <label className={labelClass}>
            Haltbar bis (MHD)
            <input type="date" value={bestBefore} onChange={(e) => setBestBefore(e.target.value)} className={inputClass} />
          </label>
          <label className={labelClass}>
            Eingefroren am
            <input type="date" value={frozenOn} onChange={(e) => setFrozenOn(e.target.value)} className={inputClass} />
          </label>
          <label className={labelClass}>
            Mindestbestand
            <input
              value={minQuantity}
              onChange={(e) => setMinQuantity(e.target.value)}
              inputMode="decimal"
              placeholder="–"
              className={inputClass}
            />
          </label>
        </div>
        <label className={labelClass}>
          Notiz
          <input value={note} onChange={(e) => setNote(e.target.value)} maxLength={500} placeholder="z. B. 4 Portionen" className={inputClass} />
        </label>

        {error && <p className="text-sm text-red-500">{error}</p>}

        <div className="flex items-center justify-between gap-2 pt-1">
          {item ? (
            <div className="flex gap-1">
              <button
                type="button"
                onClick={() => remove.mutate(item.id, { onSuccess: onClose })}
                className="px-3 py-2 text-sm text-red-400 hover:text-red-600"
              >
                Löschen
              </button>
              {shoppingAvailable && (
                <button
                  type="button"
                  onClick={() => onToShopping(item)}
                  className="px-3 py-2 text-sm text-indigo-500 hover:text-indigo-700"
                >
                  🛒 Auf Liste
                </button>
              )}
            </div>
          ) : (
            <span />
          )}
          <button
            type="submit"
            disabled={!valid || pending}
            className="px-5 py-2 rounded-lg bg-indigo-500 text-white text-sm font-medium hover:bg-indigo-600 disabled:opacity-50"
          >
            {pending ? '…' : 'Speichern'}
          </button>
        </div>
      </form>
    </Sheet>
  )
}
