// Formatting helpers. Sri Lanka writes money with Western grouping: Rs. 1,234,567

const lkr = new Intl.NumberFormat('en-LK', { maximumFractionDigits: 0 })

export const formatLKR = (n: number) => `Rs. ${lkr.format(Math.round(n))}`

export function formatMoney(amount: string | number, currency: string) {
  const n = typeof amount === 'string' ? Number(amount) : amount
  return `${currency} ${n.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`
}

export function formatDate(iso: string) {
  return new Date(iso + (iso.length === 10 ? 'T00:00:00' : '')).toLocaleDateString('en-GB', {
    day: 'numeric', month: 'short', year: 'numeric',
  })
}

/** "2026-04" → "Apr" */
export function monthShort(ym: string) {
  return new Date(`${ym}-01T00:00:00`).toLocaleDateString('en-GB', { month: 'short' })
}

/** Sri Lankan tax year for a date: April–March. 2027-02-01 → "2026/27" */
export function taxYearOf(d = new Date()) {
  const start = d.getMonth() >= 3 ? d.getFullYear() : d.getFullYear() - 1
  return `${start}/${String(start + 1).slice(2)}`
}

/** The current tax year and the two before it, for the year picker */
export function recentTaxYears(count = 3) {
  const start = Number(taxYearOf().slice(0, 4))
  return Array.from({ length: count }, (_, i) => `${start - i}/${String(start - i + 1).slice(2)}`)
}

/** Today's date in the USER'S time zone as YYYY-MM-DD.
 *  (toISOString() would give the UTC date — wrong in Sri Lanka between 00:00 and 05:30.) */
export function todayISO() {
  const d = new Date()
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`
}

export function daysUntil(iso: string) {
  const ms = new Date(iso + 'T00:00:00').getTime() - new Date(todayISO() + 'T00:00:00').getTime()
  return Math.round(ms / 86_400_000)
}

export const CURRENCIES = ['USD', 'GBP', 'EUR', 'AUD', 'SGD', 'INR', 'LKR']

export const CATEGORY_LABELS: Record<string, string> = {
  platform_fees: 'Platform fees',
  software: 'Software',
  internet: 'Internet',
  equipment: 'Equipment',
  coworking: 'Co-working',
  home_office: 'Home office',
  other: 'Other',
}
