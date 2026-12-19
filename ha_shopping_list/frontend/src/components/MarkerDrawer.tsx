import { useState } from 'react'
import type { Marker } from '../api/client'
import { useCreateMarker, useDeleteMarker, useMarkers, useUpdateMarker } from '../hooks/useShoppingList'
import { MarkerBadge } from './Markers'

const DEFAULT_COLOR = '#22c55e'
const inputClass =
  'rounded-lg border border-gray-200 px-2 py-1.5 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-400'

function MarkerRow({ marker }: { marker: Marker }) {
  const update = useUpdateMarker()
  const remove = useDeleteMarker()
  const [editing, setEditing] = useState(false)
  const [name, setName] = useState(marker.name)
  const [short, setShort] = useState(marker.short)
  const [color, setColor] = useState(marker.color)

  function handleSave(e: React.FormEvent) {
    e.preventDefault()
    if (!name.trim() || !short.trim()) return
    update.mutate(
      { id: marker.id, data: { name: name.trim(), short: short.trim(), color } },
      { onSuccess: () => setEditing(false) },
    )
  }

  if (editing) {
    return (
      <li className="py-2">
        <form onSubmit={handleSave} className="flex flex-col gap-2">
          <div className="flex gap-2">
            <input value={name} onChange={(e) => setName(e.target.value)} maxLength={50} className={`flex-1 min-w-0 ${inputClass}`} />
            <input value={short} onChange={(e) => setShort(e.target.value)} maxLength={3} className={`w-14 ${inputClass}`} />
            <input type="color" value={color} onChange={(e) => setColor(e.target.value)} className="w-9 h-9 rounded cursor-pointer" />
          </div>
          <div className="flex justify-end gap-2">
            <button type="button" onClick={() => setEditing(false)} className="px-3 py-1.5 text-sm text-gray-400 hover:text-gray-600">
              Abbrechen
            </button>
            <button type="submit" disabled={update.isPending} className="px-3 py-1.5 rounded-lg bg-indigo-500 text-white text-sm disabled:opacity-50">
              Speichern
            </button>
          </div>
        </form>
      </li>
    )
  }

  return (
    <li className="flex items-center gap-2 py-2">
      <MarkerBadge marker={marker} />
      <button
        onClick={() => {
          setName(marker.name)
          setShort(marker.short)
          setColor(marker.color)
          setEditing(true)
        }}
        className="flex-1 text-left text-sm text-gray-700 hover:text-indigo-600"
        title="Bearbeiten"
      >
        {marker.name}
      </button>
      <button
        onClick={() => remove.mutate(marker.id)}
        aria-label={`${marker.name} löschen`}
        className="text-gray-300 hover:text-red-400 text-sm p-1 rounded transition-colors"
      >
        ✕
      </button>
    </li>
  )
}

export default function MarkerDrawer({ onClose }: { onClose: () => void }) {
  const { data: markers = [] } = useMarkers()
  const createMarker = useCreateMarker()
  const [name, setName] = useState('')
  const [short, setShort] = useState('')
  const [color, setColor] = useState(DEFAULT_COLOR)

  function handleCreate(e: React.FormEvent) {
    e.preventDefault()
    const trimmedName = name.trim()
    const trimmedShort = (short.trim() || trimmedName.slice(0, 1)).toUpperCase()
    if (!trimmedName) return
    const maxOrder = markers.reduce((m, c) => Math.max(m, c.sort_order), -1)
    createMarker.mutate(
      { name: trimmedName, short: trimmedShort, color, sort_order: maxOrder + 1 },
      {
        onSuccess: () => {
          setName('')
          setShort('')
        },
      },
    )
  }

  return (
    <div className="fixed inset-0 z-40 flex justify-end">
      <div className="absolute inset-0 bg-black/30" onClick={onClose} />
      <aside className="relative z-50 w-80 max-w-full bg-white h-full shadow-xl flex flex-col">
        <header className="flex items-center justify-between px-4 py-3 border-b border-gray-100">
          <h2 className="font-semibold text-gray-800">Markierungen</h2>
          <button onClick={onClose} aria-label="Schließen" className="text-gray-400 hover:text-gray-600 text-lg p-1">
            ✕
          </button>
        </header>

        <p className="px-4 pt-3 text-xs text-gray-400">
          Tipp: „Milch (A)“ eintippen setzt automatisch die Markierung mit Kürzel A.
        </p>

        <ul className="flex-1 overflow-y-auto divide-y divide-gray-50 px-4 py-2">
          {markers.map((m) => (
            <MarkerRow key={m.id} marker={m} />
          ))}
        </ul>

        <form onSubmit={handleCreate} className="p-4 border-t border-gray-100 flex gap-2">
          <input
            value={name}
            onChange={(e) => setName(e.target.value)}
            placeholder="Neue Markierung…"
            maxLength={50}
            className={`flex-1 min-w-0 ${inputClass}`}
          />
          <input
            value={short}
            onChange={(e) => setShort(e.target.value)}
            placeholder="Kürzel"
            maxLength={3}
            className={`w-16 ${inputClass}`}
          />
          <input type="color" value={color} onChange={(e) => setColor(e.target.value)} aria-label="Farbe" className="w-9 h-9 rounded cursor-pointer" />
          <button
            type="submit"
            disabled={createMarker.isPending}
            className="px-3 py-2 rounded-lg bg-indigo-500 text-white text-sm font-medium hover:bg-indigo-600 disabled:opacity-50 transition-colors"
          >
            +
          </button>
        </form>
      </aside>
    </div>
  )
}
