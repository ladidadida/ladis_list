import { useState } from 'react'
import type { Area, StockItem } from '../api/client'
import { useAdjustStock, useBarcodeLookup, useSaveBarcode } from '../hooks/usePantry'
import { formatAmount, formatDate } from '../lib/format'
import NameInput from './NameInput'
import Sheet from './Sheet'

export interface StorePrefill {
  name: string
  unit: string | null
  area_id: number | null
  barcode: string
}

interface Props {
  code: string
  areas: Area[]
  stock: StockItem[]
  onStore: (prefill: StorePrefill) => void
  onScanAgain: () => void
  onClose: () => void
}

const stepButton =
  'w-9 h-9 flex items-center justify-center rounded-lg border border-gray-200 text-gray-600 text-lg hover:bg-gray-50 active:bg-gray-100 disabled:opacity-30'

const SOURCE_LABEL = { local: 'bekannt', openfoodfacts: 'Open Food Facts' } as const

export default function ScanResultSheet({ code, areas, stock, onStore, onScanAgain, onClose }: Props) {
  const { data: result, isLoading, isError } = useBarcodeLookup(code)
  const adjust = useAdjustStock()
  const saveBarcode = useSaveBarcode()
  const [edited, setEdited] = useState<string | null>(null)

  const name = edited ?? result?.name ?? ''
  const key = name.trim().toLocaleLowerCase()
  const matches = key ? stock.filter((i) => i.name.trim().toLocaleLowerCase() === key) : []
  const areaName = (id: number) => areas.find((a) => a.id === id)?.name ?? ''

  function remember(item: StockItem) {
    if (!name.trim()) return
    saveBarcode.mutate({
      code: result?.code ?? code,
      name: name.trim(),
      unit: item.unit,
      area_id: item.area_id,
    })
  }

  function step(item: StockItem, delta: number) {
    adjust.mutate({ id: item.id, delta })
    if (result?.source !== 'local' || result.name !== name.trim()) remember(item)
  }

  function store() {
    const last = matches[0]
    onStore({
      name: name.trim(),
      unit: last?.unit ?? result?.unit ?? null,
      area_id: last?.area_id ?? result?.area_id ?? null,
      barcode: result?.code ?? code,
    })
  }

  return (
    <Sheet title="Gescannt" onClose={onClose}>
      <div className="flex flex-col gap-3 p-4">
        <div className="flex items-center justify-between gap-2 text-xs text-gray-400">
          <span className="font-mono truncate">{result?.code ?? code}</span>
          {result?.source && (
            <span className="shrink-0 rounded bg-gray-100 px-1.5 py-0.5 text-gray-500">{SOURCE_LABEL[result.source]}</span>
          )}
        </div>

        {isLoading ? (
          <p className="py-4 text-center text-sm text-gray-400">Suche Produkt…</p>
        ) : (
          <>
            {isError && <p className="text-sm text-red-500">Nachschlagen fehlgeschlagen – Name bitte selbst eingeben.</p>}
            {!isError && !result?.name && (
              <p className="text-sm text-gray-500">Unbekannter Code. Wie heißt der Artikel? Beim Speichern merkt sich das Lager den Code.</p>
            )}
            <NameInput value={name} onChange={setEdited} autoFocus={!result?.name} />
            {(result?.brand || result?.package) && (
              <p className="text-xs text-gray-400">{[result.brand, result.package].filter(Boolean).join(' · ')}</p>
            )}

            {matches.length > 0 ? (
              <ul className="divide-y divide-gray-50 rounded-xl border border-gray-100 px-2">
                {matches.map((item) => (
                  <li key={item.id} className="flex items-center gap-2 py-2">
                    <div className="flex-1 min-w-0 text-sm">
                      <span className="text-gray-700">{areaName(item.area_id)}</span>
                      {item.best_before && (
                        <span className="ml-1.5 text-xs text-gray-400">MHD {formatDate(item.best_before)}</span>
                      )}
                    </div>
                    <button
                      onClick={() => step(item, -1)}
                      disabled={item.quantity <= 0}
                      aria-label={`${item.name} aus ${areaName(item.area_id)} entnehmen`}
                      className={stepButton}
                    >
                      −
                    </button>
                    <span className="w-12 text-center text-sm tabular-nums text-gray-700">
                      {formatAmount(item.quantity)}
                      {item.unit && <span className="block text-[10px] text-gray-400 leading-tight truncate">{item.unit}</span>}
                    </span>
                    <button
                      onClick={() => step(item, 1)}
                      aria-label={`${item.name} in ${areaName(item.area_id)} hinzufügen`}
                      className={stepButton}
                    >
                      +
                    </button>
                  </li>
                ))}
              </ul>
            ) : (
              name.trim() && <p className="text-sm text-gray-400">Nicht im Lager.</p>
            )}
          </>
        )}

        <div className="flex items-center justify-between gap-2 pt-1">
          <button onClick={onScanAgain} className="px-3 py-2 text-sm text-indigo-500 hover:text-indigo-700">
            Weiter scannen
          </button>
          <button
            onClick={store}
            disabled={!name.trim() || isLoading}
            className="px-5 py-2 rounded-lg bg-indigo-500 text-white text-sm font-medium hover:bg-indigo-600 disabled:opacity-50"
          >
            Einlagern…
          </button>
        </div>
      </div>
    </Sheet>
  )
}
