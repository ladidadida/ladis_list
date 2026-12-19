import type { StockItem } from '../api/client'
import { useAdjustStock } from '../hooks/usePantry'
import { expiryState, formatAge, formatAmount, formatDate } from '../lib/format'

interface Props {
  item: StockItem
  onEdit: (item: StockItem) => void
  onToShopping: (item: StockItem) => void
  shoppingAvailable: boolean
}

const EXPIRY_STYLE = {
  expired: 'bg-red-100 text-red-700',
  soon: 'bg-amber-100 text-amber-700',
  ok: 'bg-gray-100 text-gray-500',
} as const

const stepButton =
  'w-9 h-9 flex items-center justify-center rounded-lg border border-gray-200 text-gray-600 text-lg hover:bg-gray-50 active:bg-gray-100 disabled:opacity-30'

export default function StockRow({ item, onEdit, onToShopping, shoppingAvailable }: Props) {
  const adjust = useAdjustStock()
  const empty = item.quantity <= 0
  const expiry = expiryState(item.best_before)

  return (
    <li className={`flex items-center gap-2 py-2 px-1 ${empty ? 'opacity-50' : ''}`}>
      <button onClick={() => onEdit(item)} className="flex-1 min-w-0 text-left">
        <div className="flex items-center gap-1.5 flex-wrap">
          <span className={`text-sm ${empty ? 'line-through text-gray-400' : 'text-gray-800'}`}>{item.name}</span>
          {item.best_before && expiry && (
            <span className={`text-[11px] px-1.5 py-0.5 rounded ${EXPIRY_STYLE[expiry]}`} title="Mindestens haltbar bis">
              MHD {formatDate(item.best_before)}
            </span>
          )}
          {item.frozen_on && (
            <span className="text-[11px] px-1.5 py-0.5 rounded bg-sky-50 text-sky-700" title={`Eingefroren am ${formatDate(item.frozen_on)}`}>
              ❄ {formatAge(item.frozen_on)}
            </span>
          )}
          {item.needs_restock && (
            <span className="text-[11px] px-1.5 py-0.5 rounded bg-indigo-50 text-indigo-600">nachkaufen</span>
          )}
        </div>
        {item.note && <p className="text-xs text-gray-400 truncate">{item.note}</p>}
      </button>

      {item.needs_restock && shoppingAvailable && (
        <button
          onClick={() => onToShopping(item)}
          aria-label={`${item.name} auf die Einkaufsliste`}
          title="Auf die Einkaufsliste"
          className="w-9 h-9 flex items-center justify-center rounded-lg text-indigo-500 hover:bg-indigo-50"
        >
          🛒
        </button>
      )}
      <button
        onClick={() => adjust.mutate({ id: item.id, delta: -1 })}
        disabled={empty}
        aria-label={`${item.name} entnehmen`}
        className={stepButton}
      >
        −
      </button>
      <span className="w-14 text-center text-sm tabular-nums text-gray-700">
        {formatAmount(item.quantity)}
        {item.unit && <span className="block text-[10px] text-gray-400 leading-tight truncate">{item.unit}</span>}
      </span>
      <button
        onClick={() => adjust.mutate({ id: item.id, delta: 1 })}
        aria-label={`${item.name} hinzufügen`}
        className={stepButton}
      >
        +
      </button>
    </li>
  )
}
