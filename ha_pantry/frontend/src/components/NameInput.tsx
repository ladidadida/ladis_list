import { useState } from 'react'
import { useSuggestions } from '../hooks/usePantry'

interface Props {
  value: string
  onChange: (value: string) => void
  autoFocus?: boolean
  className?: string
}

export default function NameInput({ value, onChange, autoFocus, className = '' }: Props) {
  const [open, setOpen] = useState(false)
  const [highlight, setHighlight] = useState(-1)
  const { data: suggestions = [] } = useSuggestions(value)
  const visible = value.trim()
    ? suggestions.filter((s) => s.name.toLocaleLowerCase() !== value.trim().toLocaleLowerCase())
    : []
  const show = open && visible.length > 0

  function pick(name: string) {
    onChange(name)
    setOpen(false)
    setHighlight(-1)
  }

  function handleKeyDown(e: React.KeyboardEvent<HTMLInputElement>) {
    if (!show) return
    if (e.key === 'ArrowDown') {
      e.preventDefault()
      setHighlight((h) => (h + 1) % visible.length)
    } else if (e.key === 'ArrowUp') {
      e.preventDefault()
      setHighlight((h) => (h <= 0 ? visible.length - 1 : h - 1))
    } else if (e.key === 'Enter' && highlight >= 0) {
      e.preventDefault()
      pick(visible[highlight].name)
    } else if (e.key === 'Escape') {
      setOpen(false)
    }
  }

  return (
    <div className={`relative ${className}`}>
      <input
        value={value}
        onChange={(e) => {
          onChange(e.target.value)
          setOpen(true)
          setHighlight(-1)
        }}
        onFocus={() => setOpen(true)}
        onBlur={() => setOpen(false)}
        onKeyDown={handleKeyDown}
        autoFocus={autoFocus}
        autoComplete="off"
        role="combobox"
        aria-expanded={show}
        placeholder="Artikel…"
        maxLength={200}
        className="w-full rounded-lg border border-gray-200 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-400"
      />
      {show && (
        <ul
          role="listbox"
          className="absolute left-0 right-0 top-full mt-1 z-20 bg-white border border-gray-100 rounded-lg shadow-lg overflow-hidden"
        >
          {visible.map((s, idx) => (
            <li
              key={`${s.source}-${s.name}`}
              role="option"
              aria-selected={idx === highlight}
              onMouseDown={(e) => {
                e.preventDefault()
                pick(s.name)
              }}
              className={`flex items-center justify-between px-3 py-2.5 text-sm cursor-pointer ${idx === highlight ? 'bg-indigo-50' : 'hover:bg-gray-50'}`}
            >
              <span className="text-gray-800">{s.name}</span>
              <span className="text-xs text-gray-400">{s.source === 'stock' ? 'im Lager' : 'Einkauf'}</span>
            </li>
          ))}
        </ul>
      )}
    </div>
  )
}
