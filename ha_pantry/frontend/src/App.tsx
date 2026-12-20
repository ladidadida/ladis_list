import { useEffect, useState } from 'react'
import type { StockItem } from './api/client'
import AreaSheet from './components/AreaSheet'
import ImportSheet from './components/ImportSheet'
import ItemSheet from './components/ItemSheet'
import PutAwaySheet from './components/PutAwaySheet'
import ScanResultSheet, { type StorePrefill } from './components/ScanResultSheet'
import ScanSheet from './components/ScanSheet'
import StockRow from './components/StockRow'
import { useKeyboardScanner } from './hooks/useKeyboardScanner'
import { useAreas, useShoppingStatus, useStock, useToShopping } from './hooks/usePantry'
import { EXPIRY_WARN_DAYS, daysUntil, formatAmount } from './lib/format'

type Filter = 'all' | 'expiring' | 'restock'

const FILTERS: [Filter, string][] = [
  ['all', 'Alle'],
  ['expiring', `Läuft bald ab`],
  ['restock', 'Nachkaufen'],
]

function matchesFilter(item: StockItem, filter: Filter): boolean {
  if (filter === 'restock') return item.needs_restock
  if (filter === 'expiring') {
    return item.quantity > 0 && item.best_before !== null && daysUntil(item.best_before) <= EXPIRY_WARN_DAYS
  }
  return true
}

export default function App() {
  const { data: areas = [], isLoading: areasLoading } = useAreas()
  const { data: stock = [], isLoading: stockLoading } = useStock()
  const { data: status } = useShoppingStatus()
  const toShopping = useToShopping()
  const shoppingAvailable = status?.available ?? false

  const [filter, setFilter] = useState<Filter>('all')
  const [search, setSearch] = useState('')
  const [editing, setEditing] = useState<StockItem | null | undefined>(undefined)
  const [newInArea, setNewInArea] = useState<number | undefined>(undefined)
  const [menuOpen, setMenuOpen] = useState(false)
  const [areasOpen, setAreasOpen] = useState(false)
  const [putAwayOpen, setPutAwayOpen] = useState(false)
  const [importOpen, setImportOpen] = useState(false)
  const [toast, setToast] = useState<string | null>(null)
  const [scanning, setScanning] = useState(false)
  const [scannedCode, setScannedCode] = useState<string | null>(null)
  const [prefill, setPrefill] = useState<StorePrefill | undefined>(undefined)

  const sheetOpen =
    editing !== undefined || areasOpen || putAwayOpen || importOpen || scanning || scannedCode !== null
  useKeyboardScanner(showScan, areas.length > 0 && !sheetOpen)

  function showScan(code: string) {
    setScanning(false)
    setScannedCode(code)
  }

  useEffect(() => {
    if (!toast) return
    const timer = setTimeout(() => setToast(null), 3500)
    return () => clearTimeout(timer)
  }, [toast])

  const query = search.trim().toLocaleLowerCase()
  const visible = stock.filter(
    (i) =>
      matchesFilter(i, filter) &&
      (!query || i.name.toLocaleLowerCase().includes(query) || i.note?.toLocaleLowerCase().includes(query)),
  )
  const counts = new Map<number, number>()
  for (const i of stock) counts.set(i.area_id, (counts.get(i.area_id) ?? 0) + 1)
  const expiringCount = stock.filter((i) => matchesFilter(i, 'expiring')).length
  const restockCount = stock.filter((i) => i.needs_restock).length

  function sendToShopping(item: StockItem) {
    const missing = item.min_quantity !== null ? item.min_quantity - item.quantity : 0
    const quantity = missing > 0 ? `${formatAmount(missing)}${item.unit ? ` ${item.unit}` : 'x'}` : null
    toShopping.mutate(
      { id: item.id, listId: null, quantity },
      {
        onSuccess: (r) =>
          setToast(r.added ? `${item.name} steht jetzt auf der Einkaufsliste.` : `${item.name} steht schon auf der Einkaufsliste.`),
        onError: () => setToast('Die Shopping List ist nicht erreichbar.'),
      },
    )
  }

  function openNew(areaId?: number) {
    setNewInArea(areaId)
    setPrefill(undefined)
    setEditing(null)
  }

  function storeScanned(data: StorePrefill) {
    setScannedCode(null)
    setNewInArea(undefined)
    setPrefill(data)
    setEditing(null)
  }

  const loading = areasLoading || stockLoading

  return (
    <div className="min-h-screen bg-gray-50">
      <header className="sticky top-0 z-30 bg-white border-b border-gray-100 shadow-sm">
        <div className="max-w-lg mx-auto flex items-center justify-between px-4 py-3">
          <h1 className="text-lg font-bold text-gray-800">📦 Lager</h1>
          <div className="relative">
            <button
              onClick={() => setMenuOpen((o) => !o)}
              aria-haspopup="menu"
              aria-expanded={menuOpen}
              aria-label="Menü"
              className="w-10 h-10 flex items-center justify-center text-lg text-gray-600 hover:text-indigo-600 rounded-lg hover:bg-gray-50"
            >
              ⋯
            </button>
            {menuOpen && (
              <>
                <div className="fixed inset-0 z-30" onClick={() => setMenuOpen(false)} />
                <ul role="menu" className="absolute right-0 top-full mt-1 z-40 w-56 bg-white border border-gray-100 rounded-lg shadow-lg py-1">
                  {(
                    [
                      ['🛒 Einkauf einräumen', () => setPutAwayOpen(true), !shoppingAvailable],
                      ['📥 Importieren', () => setImportOpen(true), areas.length === 0],
                      ['🗂️ Bereiche', () => setAreasOpen(true), false],
                    ] as const
                  ).map(([label, action, disabled]) => (
                    <li key={label}>
                      <button
                        role="menuitem"
                        disabled={disabled}
                        onClick={() => {
                          setMenuOpen(false)
                          action()
                        }}
                        className="w-full text-left px-4 py-2.5 text-sm text-gray-700 hover:bg-gray-50 disabled:text-gray-300"
                      >
                        {label}
                        {disabled && label.includes('Einkauf') && (
                          <span className="block text-xs">Shopping List nicht erreichbar</span>
                        )}
                      </button>
                    </li>
                  ))}
                </ul>
              </>
            )}
          </div>
        </div>
        <div className="max-w-lg mx-auto px-4 pb-3 flex flex-col gap-2">
          <input
            type="search"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Im Lager suchen…"
            className="w-full rounded-lg border border-gray-200 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-400"
          />
          <div className="flex gap-2">
            {FILTERS.map(([key, label]) => {
              const count = key === 'expiring' ? expiringCount : key === 'restock' ? restockCount : 0
              return (
                <button
                  key={key}
                  onClick={() => setFilter(key)}
                  className={`px-3 py-1.5 rounded-full text-xs font-medium ${filter === key ? 'bg-indigo-500 text-white' : 'bg-gray-100 text-gray-600'}`}
                >
                  {label}
                  {count > 0 && <span className="ml-1 opacity-80">{count}</span>}
                </button>
              )
            })}
          </div>
        </div>
      </header>

      <main className="max-w-lg mx-auto px-4 pb-24 pt-4 flex flex-col gap-4">
        {loading && <p className="text-center text-sm text-gray-400 py-4">Laden…</p>}

        {!loading && areas.length === 0 && (
          <p className="text-center text-sm text-gray-400 py-8">Noch keine Bereiche – lege über ⋯ → Bereiche einen an.</p>
        )}

        {!loading && stock.length > 0 && visible.length === 0 && (
          <p className="text-center text-sm text-gray-400 py-8">Nichts gefunden.</p>
        )}

        {areas.map((area) => {
          const items = visible.filter((i) => i.area_id === area.id)
          if (items.length === 0 && (filter !== 'all' || query)) return null
          return (
            <section key={area.id}>
              <div className="flex items-center justify-between px-1 mb-1">
                <h2 className="text-xs font-semibold uppercase tracking-wide text-gray-400">
                  {area.is_freezer ? '❄ ' : ''}
                  {area.name}
                </h2>
                <button
                  onClick={() => openNew(area.id)}
                  aria-label={`Artikel in ${area.name} legen`}
                  className="text-gray-300 hover:text-indigo-500 text-lg leading-none px-1"
                >
                  +
                </button>
              </div>
              <div className="bg-white rounded-xl shadow-sm border border-gray-100 px-3">
                {items.length === 0 ? (
                  <p className="py-3 text-sm text-gray-300">leer</p>
                ) : (
                  <ul className="divide-y divide-gray-50">
                    {items.map((item) => (
                      <StockRow
                        key={item.id}
                        item={item}
                        onEdit={setEditing}
                        onToShopping={sendToShopping}
                        shoppingAvailable={shoppingAvailable}
                      />
                    ))}
                  </ul>
                )}
              </div>
            </section>
          )
        })}
      </main>

      {areas.length > 0 && (
        <div className="fixed bottom-6 right-6 z-20 flex flex-col items-center gap-3">
          <button
            onClick={() => setScanning(true)}
            aria-label="Barcode scannen"
            title="Barcode scannen"
            className="w-12 h-12 rounded-full bg-white text-xl shadow-lg border border-gray-100 hover:bg-gray-50 active:bg-gray-100"
          >
            <svg viewBox="0 0 24 24" className="w-6 h-6 mx-auto text-indigo-600" fill="none" stroke="currentColor" strokeWidth="2" aria-hidden="true">
              <path d="M3 7V5a2 2 0 0 1 2-2h2M17 3h2a2 2 0 0 1 2 2v2M21 17v2a2 2 0 0 1-2 2h-2M7 21H5a2 2 0 0 1-2-2v-2" />
              <path d="M7 8v8M10 8v8M13 8v8M17 8v8" />
            </svg>
          </button>
          <button
            onClick={() => openNew()}
            aria-label="Artikel ins Lager legen"
            className="w-14 h-14 rounded-full bg-indigo-500 text-white text-3xl shadow-lg hover:bg-indigo-600 active:bg-indigo-700"
          >
            +
          </button>
        </div>
      )}

      {toast && (
        <div role="status" className="fixed bottom-24 left-1/2 -translate-x-1/2 z-50 bg-gray-800 text-white text-sm px-4 py-2 rounded-lg shadow-lg max-w-[90vw]">
          {toast}
        </div>
      )}

      {editing !== undefined && (
        <ItemSheet
          item={editing}
          areas={areas}
          defaultAreaId={newInArea}
          prefill={editing === null ? prefill : undefined}
          shoppingAvailable={shoppingAvailable}
          onToShopping={sendToShopping}
          onClose={() => setEditing(undefined)}
        />
      )}
      {scanning && <ScanSheet onDetected={showScan} onClose={() => setScanning(false)} />}
      {scannedCode !== null && (
        <ScanResultSheet
          key={scannedCode}
          code={scannedCode}
          areas={areas}
          stock={stock}
          onStore={storeScanned}
          onScanAgain={() => {
            setScannedCode(null)
            setScanning(true)
          }}
          onClose={() => setScannedCode(null)}
        />
      )}
      {areasOpen && <AreaSheet itemCounts={counts} onClose={() => setAreasOpen(false)} />}
      {importOpen && (
        <ImportSheet
          areas={areas}
          onClose={() => setImportOpen(false)}
          onDone={(message) => {
            setImportOpen(false)
            setToast(message)
          }}
        />
      )}
      {putAwayOpen && (
        <PutAwaySheet
          areas={areas}
          onClose={() => setPutAwayOpen(false)}
          onDone={(message) => {
            setPutAwayOpen(false)
            setToast(message)
          }}
        />
      )}
    </div>
  )
}
