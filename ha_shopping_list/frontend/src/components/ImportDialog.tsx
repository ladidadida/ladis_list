import { useState } from 'react'
import { previewImport, type Category, type ImportFormat, type ImportRow } from '../api/client'
import { useCreateItemsBulk, useMarkers } from '../hooks/useShoppingList'
import { MarkerPicker } from './Markers'

interface Props {
  categories: Category[]
  listId: number | undefined
  listName: string
  onClose: () => void
}

interface DraftRow extends ImportRow {
  include: boolean
}

const MAX_ITEMS = 500
const inputClass =
  'rounded-lg border border-gray-200 px-2 py-1.5 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-400'

export default function ImportDialog({ categories, listId, listName, onClose }: Props) {
  const { data: markers = [] } = useMarkers()
  const bulk = useCreateItemsBulk(listId)
  const [format, setFormat] = useState<ImportFormat>('text')
  const [content, setContent] = useState('')
  const [rows, setRows] = useState<DraftRow[] | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const selected = rows?.filter((r) => r.include && r.name.trim()) ?? []

  async function handleFile(file: File) {
    setContent(await file.text())
    setFormat(file.name.toLowerCase().endsWith('.csv') ? 'csv' : 'text')
    setRows(null)
  }

  async function handlePreview() {
    setLoading(true)
    setError(null)
    try {
      const result = await previewImport(format, content)
      setRows(result.map((r) => ({ ...r, include: true })))
    } catch {
      setError('Die Vorschau konnte nicht erstellt werden.')
    } finally {
      setLoading(false)
    }
  }

  function patchRow(idx: number, patch: Partial<DraftRow>) {
    setRows((prev) => prev?.map((r, i) => (i === idx ? { ...r, ...patch } : r)) ?? null)
  }

  function handleImport() {
    bulk.mutate(
      selected.slice(0, MAX_ITEMS).map((r) => ({
        name: r.name.trim(),
        quantity: r.quantity?.trim() || null,
        category_id: r.category_id,
        marker_ids: r.marker_ids,
      })),
      {
        onSuccess: onClose,
        onError: () => setError('Der Import ist fehlgeschlagen.'),
      },
    )
  }

  return (
    <div className="fixed inset-0 z-40 flex items-end sm:items-center justify-center">
      <div className="absolute inset-0 bg-black/30" onClick={onClose} />
      <div className="relative z-50 w-full sm:max-w-2xl max-h-[90vh] bg-white sm:rounded-xl rounded-t-xl shadow-xl flex flex-col">
        <header className="flex items-center justify-between px-4 py-3 border-b border-gray-100">
          <h2 className="font-semibold text-gray-800">Importieren nach „{listName}“</h2>
          <button onClick={onClose} aria-label="Schließen" className="text-gray-400 hover:text-gray-600 text-lg p-1">
            ✕
          </button>
        </header>

        <div className="flex-1 overflow-y-auto p-4 flex flex-col gap-3">
          {rows === null ? (
            <>
              <div className="flex gap-2 items-center">
                {(['text', 'csv'] as const).map((f) => (
                  <button
                    key={f}
                    type="button"
                    onClick={() => setFormat(f)}
                    className={`px-3 py-1.5 rounded-lg text-sm ${format === f ? 'bg-indigo-500 text-white' : 'bg-gray-100 text-gray-600'}`}
                  >
                    {f === 'text' ? 'Text' : 'CSV'}
                  </button>
                ))}
                <label className="ml-auto text-sm text-indigo-600 hover:text-indigo-700 cursor-pointer">
                  Datei wählen…
                  <input
                    type="file"
                    accept=".txt,.csv,text/plain,text/csv"
                    className="hidden"
                    onChange={(e) => {
                      const file = e.target.files?.[0]
                      if (file) void handleFile(file)
                      e.target.value = ''
                    }}
                  />
                </label>
              </div>
              <textarea
                value={content}
                onChange={(e) => setContent(e.target.value)}
                rows={10}
                placeholder={
                  format === 'text'
                    ? 'Ein Artikel pro Zeile, z. B.\n2x Milch (A)\n500 g Mehl\nBrot'
                    : 'Artikel;Menge;Kategorie;Markierung\nMilch;2;Milchprodukte;A'
                }
                className={`w-full font-mono ${inputClass}`}
              />
              <p className="text-xs text-gray-400">
                {format === 'text'
                  ? 'Mengen am Zeilenanfang („2x“, „500 g“) und Kürzel am Ende („(A)“) werden erkannt.'
                  : 'Spalten werden über die Kopfzeile erkannt (Artikel/Name, Menge, Kategorie, Markierung). Ohne Kopfzeile: 1. Spalte Name, 2. Spalte Menge.'}
              </p>
            </>
          ) : rows.length === 0 ? (
            <p className="text-sm text-gray-400 text-center py-6">Keine Artikel erkannt.</p>
          ) : (
            <ul className="flex flex-col divide-y divide-gray-100">
              {rows.map((row, idx) => (
                <li key={idx} className={`py-2 flex flex-col gap-1.5 ${row.include ? '' : 'opacity-40'}`}>
                  <div className="flex gap-2 items-center">
                    <input
                      type="checkbox"
                      checked={row.include}
                      onChange={(e) => patchRow(idx, { include: e.target.checked })}
                      aria-label="Übernehmen"
                      className="w-5 h-5 accent-indigo-500 flex-shrink-0"
                    />
                    <input
                      value={row.name}
                      onChange={(e) => patchRow(idx, { name: e.target.value })}
                      maxLength={200}
                      className={`flex-1 min-w-0 ${inputClass}`}
                    />
                    <input
                      value={row.quantity ?? ''}
                      onChange={(e) => patchRow(idx, { quantity: e.target.value })}
                      placeholder="Menge"
                      className={`w-20 ${inputClass}`}
                    />
                  </div>
                  <div className="flex gap-2 items-center pl-7 flex-wrap">
                    <select
                      value={row.category_id ?? ''}
                      onChange={(e) => patchRow(idx, { category_id: e.target.value ? Number(e.target.value) : null })}
                      className={`text-gray-600 ${inputClass}`}
                    >
                      <option value="">Ohne Kategorie</option>
                      {categories.map((c) => (
                        <option key={c.id} value={c.id}>
                          {c.name}
                        </option>
                      ))}
                    </select>
                    {row.unknown_category && row.category_id === null && (
                      <span className="text-xs text-amber-600">„{row.unknown_category}“ unbekannt</span>
                    )}
                    <MarkerPicker
                      markers={markers}
                      selected={row.marker_ids}
                      onChange={(ids) => patchRow(idx, { marker_ids: ids })}
                    />
                  </div>
                </li>
              ))}
            </ul>
          )}
          {error && <p className="text-sm text-red-500">{error}</p>}
          {selected.length > MAX_ITEMS && (
            <p className="text-sm text-amber-600">Es werden nur die ersten {MAX_ITEMS} Artikel importiert.</p>
          )}
        </div>

        <footer className="flex justify-between gap-2 px-4 py-3 border-t border-gray-100">
          {rows === null ? (
            <>
              <button onClick={onClose} className="px-3 py-2 text-sm text-gray-400 hover:text-gray-600">
                Abbrechen
              </button>
              <button
                onClick={handlePreview}
                disabled={loading || !content.trim()}
                className="px-4 py-2 rounded-lg bg-indigo-500 text-white text-sm font-medium hover:bg-indigo-600 disabled:opacity-50"
              >
                {loading ? '…' : 'Vorschau'}
              </button>
            </>
          ) : (
            <>
              <button onClick={() => setRows(null)} className="px-3 py-2 text-sm text-gray-400 hover:text-gray-600">
                Zurück
              </button>
              <button
                onClick={handleImport}
                disabled={bulk.isPending || selected.length === 0}
                className="px-4 py-2 rounded-lg bg-indigo-500 text-white text-sm font-medium hover:bg-indigo-600 disabled:opacity-50"
              >
                {bulk.isPending ? '…' : `${Math.min(selected.length, MAX_ITEMS)} Artikel importieren`}
              </button>
            </>
          )}
        </footer>
      </div>
    </div>
  )
}
