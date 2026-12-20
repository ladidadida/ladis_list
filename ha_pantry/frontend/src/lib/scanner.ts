import wasmUrl from 'zxing-wasm/reader/zxing_reader.wasm?url'

export interface Detector {
  detect(source: HTMLVideoElement | ImageBitmap): Promise<{ rawValue: string }[]>
}

interface DetectorConstructor {
  new (options?: { formats?: string[] }): Detector
  getSupportedFormats(): Promise<readonly string[]>
}

const FORMATS = ['ean_13', 'ean_8', 'upc_a', 'upc_e', 'code_128', 'code_39', 'itf', 'qr_code', 'data_matrix']

let detector: Promise<Detector> | null = null

async function nativeDetector(): Promise<Detector | null> {
  const Native = (globalThis as { BarcodeDetector?: DetectorConstructor }).BarcodeDetector
  if (!Native) return null
  try {
    const supported = await Native.getSupportedFormats()
    const formats = FORMATS.filter((f) => supported.includes(f))
    return formats.includes('ean_13') ? new Native({ formats }) : null
  } catch {
    return null
  }
}

async function wasmDetector(): Promise<Detector> {
  const { BarcodeDetector, prepareZXingModule } = await import('barcode-detector/ponyfill')
  prepareZXingModule({
    overrides: {
      locateFile: (path: string, prefix: string) => (path.endsWith('.wasm') ? wasmUrl : prefix + path),
    },
  })
  return new BarcodeDetector({ formats: FORMATS as never })
}

export function getDetector(): Promise<Detector> {
  detector ??= nativeDetector().then((native) => native ?? wasmDetector())
  return detector
}

export function cameraAvailable(): boolean {
  return window.isSecureContext && !!navigator.mediaDevices?.getUserMedia
}

export async function detectInFile(file: File): Promise<string | null> {
  const bitmap = await createImageBitmap(file)
  try {
    const found = await (await getDetector()).detect(bitmap)
    return found[0]?.rawValue ?? null
  } finally {
    bitmap.close()
  }
}
