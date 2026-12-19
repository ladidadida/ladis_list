import type { ReactNode } from 'react'

interface Props {
  title: string
  onClose: () => void
  children: ReactNode
  footer?: ReactNode
  wide?: boolean
}

export default function Sheet({ title, onClose, children, footer, wide = false }: Props) {
  return (
    <div className="fixed inset-0 z-40 flex items-end sm:items-center justify-center">
      <div className="absolute inset-0 bg-black/30" onClick={onClose} />
      <div
        role="dialog"
        aria-label={title}
        className={`relative z-50 w-full ${wide ? 'sm:max-w-2xl' : 'sm:max-w-md'} max-h-[92vh] bg-white rounded-t-xl sm:rounded-xl shadow-xl flex flex-col`}
      >
        <header className="flex items-center justify-between px-4 py-3 border-b border-gray-100">
          <h2 className="font-semibold text-gray-800">{title}</h2>
          <button onClick={onClose} aria-label="Schließen" className="text-gray-400 hover:text-gray-600 text-lg p-1">
            ✕
          </button>
        </header>
        <div className="flex-1 overflow-y-auto">{children}</div>
        {footer && <footer className="px-4 py-3 border-t border-gray-100">{footer}</footer>}
      </div>
    </div>
  )
}
