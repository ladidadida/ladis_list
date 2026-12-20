import { useEffect, useRef } from 'react'

const MAX_KEY_GAP_MS = 60
const MIN_LENGTH = 6

function isEditable(target: EventTarget | null): boolean {
  if (!(target instanceof HTMLElement)) return false
  return target.isContentEditable || ['INPUT', 'TEXTAREA', 'SELECT'].includes(target.tagName)
}

/** Picks up USB/Bluetooth scanners that type the code quickly and finish with Enter. */
export function useKeyboardScanner(onScan: (code: string) => void, enabled = true) {
  const handler = useRef(onScan)
  useEffect(() => {
    handler.current = onScan
  })

  useEffect(() => {
    if (!enabled) return
    let buffer = ''
    let last = 0
    function onKeyDown(e: KeyboardEvent) {
      if (isEditable(e.target) || e.ctrlKey || e.altKey || e.metaKey) return
      const now = performance.now()
      if (now - last > MAX_KEY_GAP_MS) buffer = ''
      last = now
      if (e.key === 'Enter') {
        if (buffer.length >= MIN_LENGTH) {
          e.preventDefault()
          handler.current(buffer)
        }
        buffer = ''
      } else if (e.key.length === 1) {
        buffer += e.key
      }
    }
    window.addEventListener('keydown', onKeyDown)
    return () => window.removeEventListener('keydown', onKeyDown)
  }, [enabled])
}
