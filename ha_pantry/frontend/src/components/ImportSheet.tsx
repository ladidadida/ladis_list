import { useState } from 'react'
import { useQueryClient } from '@tanstack/react-query'
import { createArea, previewImport, type Area, type ImportFormat, type ImportRow } from '../api/client'
import { AREAS_KEY, useCreateStockBulk } from '../hooks/usePantry'
import { formatAmount, parseAmount } from '../lib/format'
import Sheet from './Sheet'

interface Props {
  areas: Area[]
  onClose: () => void
  onDone: (message: string) => void
}

interface DraftRow extends Omit<ImportRow, 'quantity'> {
  include: boolean
  quantity: string
}

const MAX_ITEMS = 500
const inputClass =
  'rounded-lg border border-gray-200 px-2 py-1.5 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-400'

const PLACEHOLDER: Record<ImportFormat, string> = {
  text: 'Ein Artikel pro Zeile, z. B.\n\nGefrierschrank:\n2x Erbsen\n500 g Hackfleisch 31.03.2027\n\nVorratsschrank:\nReis\n3 Dosen Tomaten',
  csv: 'Artikel;Menge;Einheit;Bereich;MHD;Eingefroren;Mindestbestand;Notiz\nErbsen;2;Beutel;Gefrierschrank;31.03.2027;;1;',
}

const HINT: Record<ImportFormat, string> = {
  text: 'Mengen am Zeilenanfang („2x“, „500 g“) und ein Datum am Zeilenende (MHD) werden erkannt. Eine Zeile mit Doppelpunkt („Gefrierschrank:“) wählt den Bereich für die folgenden Zeilen.',
  csv: 'Spalten werden über die Kopfzeile erkannt: Artikel, Menge, Einheit, Bereich, MHD, Eingefroren, Mindestbestand, Notiz. Ohne Kopfzeile: 1. Spalte Name, 2. Spalte Menge.',
}

export default function ImportSheet({ areas, onClose, onDone }: Props) {
  const qc = useQueryClient()
  const bulk = useCreateStockBulk()
  const [format, setFormat] = useState<ImportFormat>('text')
  const [content, setContent] = useState('')
  const [defaultArea, setDefaultArea] = useState<number | null>(areas[0]?.id ?? null)
  const [rows, setRows] = useState<DraftRow[] | null>(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const selected = rows?.filter((r) => r.include) ?? []
  const valid = selected.every((r) => r.name.trim() && r.area_id !== null && parseAmount(r.quantity) !== null)
  const missingAreas = [
    ...new Set(rows?.filter((r) => r.include && r.unknown_area).map((r) => r.unknown_area as string) ?? []),
  ]

  async function handleFile(file: File) {
    setContent(await file.text())
    setFormat(file.name.toLowerCase().endsWith('.csv') ? 'csv' : 'text')
    setRows(null)
  }

  async function runPreview() {
    setBusy(true)
    setError(null)
    try {
      const result = await previewImport(format, content, defaultArea)
      setRows(result.map((r) => ({ ...r, include: true, quantity: formatAmount(r.quantity) })))
    } catch {
      setError('Die Vorschau konnte nicht erstellt werden.')
    } finally {
      setBusy(false)
    }
  }

  async function createMissingAreas() {
    setBusy(true)
    setError(null)
    try {
      const maxOrder = areas.reduce((m, a) => Math.max(m, a.sort_order), -1)
      for (const [i, name] of missingAreas.entries()) {
        await createArea({ name, is_freezer: /gefrier|tiefk|truhe/i.test(name), sort_order: maxOrder + 1 + i })
      }
      await qc.invalidateQueries({ queryKey: AREAS_KEY })
      const result = await previewImport(format, content, defaultArea)
      setRows((prev) =>
        result.map((r, i) => ({
          ...r,
          include: prev?.[i]?.include ?? true,
          quantity: formatAmount(r.quantity),
        })),
      )
    } catch {
      setError('Die Bereiche konnten nicht angelegt werden.')
    } finally {
      setBusy(false)
    }
  }

  function patchRow(idx: number, patch: Partial<DraftRow>) {
    setRows((prev) => prev?.map((r, i) => (i === idx ? { ...r, ...patch } : r)) ?? null)
  }

  function handleImport() {
    const items = selected.slice(0, MAX_ITEMS).map((r) => ({
      name: r.name.trim(),
      area_id: r.area_id as number,
      quantity: parseAmount(r.quantity) ?? 1,
      unit: r.unit?.trim() || null,
      best_before: r.best_before || null,
      frozen_on: r.frozen_on || null,
      min_quantity: r.min_quantity,
      note: r.note,
    }))
    bulk.mutate(items, {
      onSuccess: () => onDone(`${items.length} Artikel importiert.`),
      onError: () => setError('Der Import ist fehlgeschlagen.'),
    })
  }

  const footer =
    rows === null ? (
      <div className="flex justify-between">
        <button onClick={onClose} className="px-3 py-2 text-sm text-gray-400 hover:text-gray-600">
          Abbrechen
        </button>
        <button
          onClick={runPreview}
          disabled={busy || !content.trim()}
          className="px-4 py-2 rounded-lg bg-indigo-500 text-white text-sm font-medium hover:bg-indigo-600 disabled:opacity-50"
        >
          {busy ? '…' : 'Vorschau'}
        </button>
      </div>
    ) : (
      <div className="flex justify-between">
        <button onClick={() => setRows(null)} className="px-3 py-2 text-sm text-gray-400 hover:text-gray-600">
          Zurück
        </button>
        <button
          onClick={handleImport}
          disabled={bulk.isPending || busy || selected.length === 0 || !valid}
          className="px-4 py-2 rounded-lg bg-indigo-500 text-white text-sm font-medium hover:bg-indigo-600 disabled:opacity-50"
        >
          {bulk.isPending ? '…' : `${Math.min(selected.length, MAX_ITEMS)} Artikel importieren`}
        </button>
      </div>
    )

  return (
    <Sheet title="Ins Lager importieren" onClose={onClose} footer={footer} wide>
      <div className="p-4 flex flex-col gap-3">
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
            <label className="flex flex-col gap-1 text-xs text-gray-500">
              Bereich, wenn keiner angegeben ist
              <select
                value={defaultArea ?? ''}
                onChange={(e) => setDefaultArea(e.target.value ? Number(e.target.value) : null)}
                className={inputClass}
              >
                <option value="">– selbst wählen –</option>
                {areas.map((a) => (
                  <option key={a.id} value={a.id}>
                    {a.is_freezer ? '❄ ' : ''}
                    {a.name}
                  </option>
                ))}
              </select>
            </label>
            <textarea
              value={content}
              onChange={(e) => setContent(e.target.value)}
              rows={10}
              placeholder={PLACEHOLDER[format]}
              className={`w-full font-mono ${inputClass}`}
            />
            <p className="text-xs text-gray-400">{HINT[format]}</p>
          </>
        ) : rows.length === 0 ? (
          <p className="text-sm text-gray-400 text-center py-6">Keine Artikel erkannt.</p>
        ) : (
          <>
            {missingAreas.length > 0 && (
              <div className="flex items-center gap-2 rounded-lg bg-amber-50 border border-amber-100 px-3 py-2 text-sm text-amber-700">
                <span className="flex-1">Unbekannte Bereiche: {missingAreas.join(', ')}</span>
                <button
                  onClick={createMissingAreas}
                  disabled={busy}
                  className="px-3 py-1.5 rounded-lg bg-amber-500 text-white text-xs font-medium hover:bg-amber-600 disabled:opacity-50 whitespace-nowrap"
                >
                  Anlegen
                </button>
              </div>
            )}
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
                    <input value={row.name} onChange={(e) => patchRow(idx, { name: e.target.value })} maxLength={200} className={`flex-1 min-w-0 ${inputClass}`} />
                    <input value={row.quantity} onChange={(e) => patchRow(idx, { quantity: e.target.value })} inputMode="decimal" aria-label="Menge" className={`w-14 ${inputClass}`} />
                    <input
                      value={row.unit ?? ''}
                      onChange={(e) => patchRow(idx, { unit: e.target.value })}
                      placeholder="Einh."
                      maxLength={30}
                      aria-label="Einheit"
                      className={`w-16 ${inputClass}`}
                    />
                  </div>
                  <div className="flex gap-2 items-center pl-7">
                    <select
                      value={row.area_id ?? ''}
                      onChange={(e) => patchRow(idx, { area_id: e.target.value ? Number(e.target.value) : null, unknown_area: null })}
                      className={`flex-1 min-w-0 ${inputClass} ${row.area_id === null ? 'border-amber-300' : ''}`}
                      aria-label="Bereich"
                    >
                      <option value="">Bereich wählen…</option>
                      {areas.map((a) => (
                        <option key={a.id} value={a.id}>
                          {a.is_freezer ? '❄ ' : ''}
                          {a.name}
                        </option>
                      ))}
                    </select>
                    <input
                      type="date"
                      value={row.best_before ?? ''}
                      onChange={(e) => patchRow(idx, { best_before: e.target.value || null })}
                      aria-label="Haltbar bis"
                      title="Haltbar bis (MHD)"
                      className={`w-36 ${inputClass}`}
                    />
                  </div>
                  {(row.unknown_area || row.note || row.min_quantity !== null || row.frozen_on) && (
                    <p className="pl-7 text-xs text-gray-400">
                      {[
                        row.unknown_area && <span key="a" className="text-amber-600">„{row.unknown_area}“ unbekannt</span>,
                        row.frozen_on && `❄ ${row.frozen_on}`,
                        row.min_quantity !== null && `Mindestbestand ${formatAmount(row.min_quantity)}`,
                        row.note,
                      ]
                        .filter(Boolean)
                        .map((part, i) => (
                          <span key={i}>
                            {i > 0 && ' · '}
                            {part}
                          </span>
                        ))}
                    </p>
                  )}
                </li>
              ))}
            </ul>
          </>
        )}
        {error && <p className="text-sm text-red-500">{error}</p>}
        {selected.length > MAX_ITEMS && <p className="text-sm text-amber-600">Es werden nur die ersten {MAX_ITEMS} Artikel importiert.</p>}
      </div>
    </Sheet>
  )
}
