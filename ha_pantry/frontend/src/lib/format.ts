export const EXPIRY_WARN_DAYS = 7
const DAY_MS = 86_400_000

export function todayIso(): string {
  const d = new Date()
  const local = new Date(d.getTime() - d.getTimezoneOffset() * 60_000)
  return local.toISOString().slice(0, 10)
}

export function daysUntil(isoDate: string): number {
  return Math.round((Date.parse(isoDate) - Date.parse(todayIso())) / DAY_MS)
}

export function formatDate(isoDate: string): string {
  const [y, m, d] = isoDate.split('-')
  return `${d}.${m}.${y.slice(2)}`
}

export function formatAmount(amount: number): string {
  return amount.toLocaleString('de-DE', { maximumFractionDigits: 2 })
}

export function formatAge(isoDate: string): string {
  const days = -daysUntil(isoDate)
  if (days < 1) return 'heute'
  if (days < 14) return `${days} T.`
  if (days < 60) return `${Math.round(days / 7)} Wo.`
  return `${Math.round(days / 30)} Mon.`
}

export type ExpiryState = 'expired' | 'soon' | 'ok'

export function expiryState(isoDate: string | null): ExpiryState | null {
  if (!isoDate) return null
  const days = daysUntil(isoDate)
  if (days < 0) return 'expired'
  if (days <= EXPIRY_WARN_DAYS) return 'soon'
  return 'ok'
}

export function parseAmount(text: string): number | null {
  const value = Number(text.trim().replace(',', '.'))
  return text.trim() && Number.isFinite(value) && value >= 0 ? value : null
}

/** Split Shopping List quantities like "2x", "500 g" into amount and unit. */
export function splitQuantity(text: string | null): { amount: number; unit: string | null } {
  const match = text?.trim().match(/^(\d+(?:[.,]\d+)?)\s*(.*)$/)
  if (!match) return { amount: 1, unit: null }
  const unit = match[2].trim()
  const isCount = !unit || ['x', '×', 'stk', 'stk.', 'stück'].includes(unit.toLowerCase())
  return { amount: Number(match[1].replace(',', '.')), unit: isCount ? null : unit }
}
