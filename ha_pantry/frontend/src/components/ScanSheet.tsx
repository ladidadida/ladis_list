import { useEffect, useRef, useState } from 'react'
import { cameraAvailable, detectInFile, getDetector } from '../lib/scanner'
import Sheet from './Sheet'

interface Props {
  onDetected: (code: string) => void
  onClose: () => void
}

type CameraState = 'starting' | 'scanning' | 'unavailable' | 'denied'

const SCAN_INTERVAL_MS = 150

export default function ScanSheet({ onDetected, onClose }: Props) {
  const videoRef = useRef<HTMLVideoElement>(null)
  const detected = useRef(onDetected)
  const [camera, setCamera] = useState<CameraState>(() => (cameraAvailable() ? 'starting' : 'unavailable'))
  const [manual, setManual] = useState('')
  const [photoMessage, setPhotoMessage] = useState<string | null>(null)

  useEffect(() => {
    detected.current = onDetected
  })

  useEffect(() => {
    if (!cameraAvailable()) return
    let stopped = false
    let stream: MediaStream | null = null
    let timer: ReturnType<typeof setTimeout> | undefined

    async function start() {
      try {
        const [media, detector] = await Promise.all([
          navigator.mediaDevices.getUserMedia({
            video: { facingMode: { ideal: 'environment' }, width: { ideal: 1280 }, height: { ideal: 720 } },
            audio: false,
          }),
          getDetector(),
        ])
        stream = media
        const video = videoRef.current
        if (stopped || !video) return
        video.srcObject = media
        await video.play()
        setCamera('scanning')

        const tick = async () => {
          if (stopped) return
          if (video.readyState >= HTMLMediaElement.HAVE_CURRENT_DATA) {
            const found = await detector.detect(video).catch(() => [])
            const code = found[0]?.rawValue
            if (code && !stopped) {
              stopped = true
              navigator.vibrate?.(80)
              detected.current(code)
              return
            }
          }
          timer = setTimeout(tick, SCAN_INTERVAL_MS)
        }
        tick()
      } catch (err) {
        if (!stopped) setCamera(err instanceof DOMException && err.name === 'NotAllowedError' ? 'denied' : 'unavailable')
      }
    }
    start()

    return () => {
      stopped = true
      clearTimeout(timer)
      stream?.getTracks().forEach((t) => t.stop())
    }
  }, [])

  async function handlePhoto(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0]
    e.target.value = ''
    if (!file) return
    setPhotoMessage('Suche Code…')
    try {
      const code = await detectInFile(file)
      if (code) onDetected(code)
      else setPhotoMessage('Kein Code erkannt – näher ran und scharf stellen.')
    } catch {
      setPhotoMessage('Das Foto konnte nicht gelesen werden.')
    }
  }

  function handleManual(e: React.FormEvent) {
    e.preventDefault()
    if (manual.trim()) onDetected(manual.trim())
  }

  return (
    <Sheet title="Scannen" onClose={onClose}>
      <div className="flex flex-col gap-4 p-4">
        {camera === 'starting' || camera === 'scanning' ? (
          <div className="relative overflow-hidden rounded-xl bg-black aspect-[4/3]">
            <video ref={videoRef} playsInline muted className="absolute inset-0 w-full h-full object-cover" />
            <div className="absolute inset-x-8 top-1/2 -translate-y-1/2 h-1/3 border-2 border-white/70 rounded-lg pointer-events-none" />
            {camera === 'starting' && (
              <p className="absolute inset-0 flex items-center justify-center text-sm text-white/80">Kamera startet…</p>
            )}
          </div>
        ) : (
          <p className="rounded-lg bg-amber-50 px-3 py-2 text-sm text-amber-800">
            {camera === 'denied'
              ? 'Der Kamerazugriff wurde verweigert. Du kannst ihn in den Browser- bzw. App-Einstellungen erlauben.'
              : 'Live-Scan geht nur, wenn Home Assistant über HTTPS geöffnet ist. Ein Foto funktioniert trotzdem.'}
          </p>
        )}

        <label className="flex items-center justify-center gap-2 rounded-lg border border-gray-200 px-4 py-2.5 text-sm text-gray-700 hover:bg-gray-50 cursor-pointer">
          📷 Foto vom Barcode aufnehmen
          <input type="file" accept="image/*" capture="environment" onChange={handlePhoto} className="sr-only" />
        </label>
        {photoMessage && <p className="text-center text-sm text-gray-500">{photoMessage}</p>}

        <form onSubmit={handleManual} className="flex gap-2">
          <input
            value={manual}
            onChange={(e) => setManual(e.target.value)}
            inputMode="numeric"
            placeholder="Code eintippen"
            aria-label="Code eintippen"
            className="flex-1 rounded-lg border border-gray-200 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-400"
          />
          <button
            type="submit"
            disabled={!manual.trim()}
            className="px-4 py-2 rounded-lg bg-indigo-500 text-white text-sm font-medium hover:bg-indigo-600 disabled:opacity-50"
          >
            Suchen
          </button>
        </form>
      </div>
    </Sheet>
  )
}
