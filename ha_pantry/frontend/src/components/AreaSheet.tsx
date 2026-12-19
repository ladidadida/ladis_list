import { useState } from 'react'
import type { Area } from '../api/client'
import { useAreas, useCreateArea, useDeleteArea, useReorderAreas, useUpdateArea } from '../hooks/usePantry'
import Sheet from './Sheet'

function AreaRow({
  area,
  itemCount,
  onMove,
  isFirst,
  isLast,
}: {
  area: Area
  itemCount: number
  onMove: (direction: -1 | 1) => void
  isFirst: boolean
  isLast: boolean
}) {
  const update = useUpdateArea()
  const remove = useDeleteArea()
  const [name, setName] = useState(area.name)

  function saveName() {
    const trimmed = name.trim()
    if (trimmed && trimmed !== area.name) update.mutate({ id: area.id, data: { name: trimmed } })
    else setName(area.name)
  }

  return (
    <li className="flex items-center gap-2 py-2">
      <div className="flex flex-col">
        <button onClick={() => onMove(-1)} disabled={isFirst} aria-label={`${area.name} nach oben`} className="text-gray-300 hover:text-gray-600 disabled:opacity-20 text-xs leading-none p-0.5">
          ▲
        </button>
        <button onClick={() => onMove(1)} disabled={isLast} aria-label={`${area.name} nach unten`} className="text-gray-300 hover:text-gray-600 disabled:opacity-20 text-xs leading-none p-0.5">
          ▼
        </button>
      </div>
      <input
        value={name}
        onChange={(e) => setName(e.target.value)}
        onBlur={saveName}
        onKeyDown={(e) => e.key === 'Enter' && (e.target as HTMLInputElement).blur()}
        maxLength={100}
        className="flex-1 min-w-0 rounded-lg border border-transparent hover:border-gray-200 focus:border-gray-200 px-2 py-1.5 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-400"
      />
      <button
        onClick={() => update.mutate({ id: area.id, data: { is_freezer: !area.is_freezer } })}
        aria-pressed={area.is_freezer}
        title="Gefrierschrank: Einfrierdatum wird automatisch gesetzt"
        className={`px-2 py-1 rounded-lg text-xs border ${area.is_freezer ? 'bg-sky-50 border-sky-200 text-sky-700' : 'border-gray-200 text-gray-400'}`}
      >
        ❄
      </button>
      <button
        onClick={() => remove.mutate(area.id)}
        disabled={itemCount > 0}
        aria-label={`${area.name} löschen`}
        title={itemCount > 0 ? `Enthält noch ${itemCount} Artikel` : 'Löschen'}
        className="text-gray-300 hover:text-red-400 disabled:hover:text-gray-300 disabled:opacity-40 text-sm p-1"
      >
        ✕
      </button>
    </li>
  )
}

export default function AreaSheet({ itemCounts, onClose }: { itemCounts: Map<number, number>; onClose: () => void }) {
  const { data: areas = [] } = useAreas()
  const create = useCreateArea()
  const reorder = useReorderAreas()
  const [name, setName] = useState('')
  const [isFreezer, setIsFreezer] = useState(false)

  function move(index: number, direction: -1 | 1) {
    const next = [...areas]
    const [moved] = next.splice(index, 1)
    next.splice(index + direction, 0, moved)
    reorder.mutate(next.map((a, i) => ({ id: a.id, sort_order: i })))
  }

  function handleCreate(e: React.FormEvent) {
    e.preventDefault()
    const trimmed = name.trim()
    if (!trimmed) return
    const maxOrder = areas.reduce((m, a) => Math.max(m, a.sort_order), -1)
    create.mutate(
      { name: trimmed, is_freezer: isFreezer, sort_order: maxOrder + 1 },
      {
        onSuccess: () => {
          setName('')
          setIsFreezer(false)
        },
      },
    )
  }

  return (
    <Sheet
      title="Bereiche"
      onClose={onClose}
      footer={
        <form onSubmit={handleCreate} className="flex gap-2">
          <input
            value={name}
            onChange={(e) => setName(e.target.value)}
            placeholder="Neuer Bereich…"
            maxLength={100}
            className="flex-1 min-w-0 rounded-lg border border-gray-200 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-400"
          />
          <button
            type="button"
            onClick={() => setIsFreezer((v) => !v)}
            aria-pressed={isFreezer}
            title="Gefrierschrank"
            className={`px-3 rounded-lg text-sm border ${isFreezer ? 'bg-sky-50 border-sky-200 text-sky-700' : 'border-gray-200 text-gray-400'}`}
          >
            ❄
          </button>
          <button type="submit" disabled={create.isPending} className="px-4 py-2 rounded-lg bg-indigo-500 text-white text-sm font-medium hover:bg-indigo-600 disabled:opacity-50">
            +
          </button>
        </form>
      }
    >
      <ul className="divide-y divide-gray-50 px-4 py-2">
        {areas.map((a, i) => (
          <AreaRow
            key={a.id}
            area={a}
            itemCount={itemCounts.get(a.id) ?? 0}
            onMove={(d) => move(i, d)}
            isFirst={i === 0}
            isLast={i === areas.length - 1}
          />
        ))}
      </ul>
    </Sheet>
  )
}
