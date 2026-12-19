import type { Marker } from '../api/client'

function textColorFor(hex: string): string {
  const n = parseInt(hex.slice(1), 16)
  const luminance = (0.299 * ((n >> 16) & 255) + 0.587 * ((n >> 8) & 255) + 0.114 * (n & 255)) / 255
  return luminance > 0.6 ? '#1f2937' : '#ffffff'
}

export function MarkerBadge({ marker, dimmed = false }: { marker: Marker; dimmed?: boolean }) {
  return (
    <span
      title={marker.name}
      style={{ backgroundColor: marker.color, color: textColorFor(marker.color) }}
      className={`inline-flex items-center justify-center min-w-5 h-5 px-1 rounded text-[11px] font-bold leading-none ${dimmed ? 'opacity-40' : ''}`}
    >
      {marker.short}
    </span>
  )
}

interface PickerProps {
  markers: Marker[]
  selected: number[]
  onChange: (ids: number[]) => void
}

export function MarkerPicker({ markers, selected, onChange }: PickerProps) {
  if (markers.length === 0) return null

  function toggle(id: number) {
    onChange(selected.includes(id) ? selected.filter((m) => m !== id) : [...selected, id])
  }

  return (
    <div className="flex flex-wrap gap-1.5">
      {markers.map((m) => {
        const active = selected.includes(m.id)
        return (
          <button
            key={m.id}
            type="button"
            onClick={() => toggle(m.id)}
            aria-pressed={active}
            style={active ? { backgroundColor: m.color, color: textColorFor(m.color), borderColor: m.color } : undefined}
            className={`px-2.5 py-1 rounded-full border text-xs font-medium transition-colors ${active ? '' : 'border-gray-200 text-gray-500 hover:border-gray-300'}`}
          >
            {m.short} · {m.name}
          </button>
        )
      })}
    </div>
  )
}
