// The four headline numbers at the top of the dashboard.

import { CalendarClock, Landmark, TrendingUp, Wallet } from 'lucide-react'
import type { ReactNode } from 'react'
import type { Summary } from '../../types'
import { daysUntil, formatDate, formatLKR } from '../../lib/format'

function Stat({ icon, label, value, sub, highlight }:
  { icon: ReactNode; label: string; value: string; sub?: ReactNode; highlight?: boolean }) {
  return (
    <div className={highlight
      ? 'rounded-2xl bg-brand-700 p-5 text-white shadow-sm'
      : 'rounded-2xl border border-ink-100 bg-white p-5'}>
      <div className={highlight ? 'flex items-center gap-2 text-brand-100' : 'flex items-center gap-2 text-ink-500'}>
        {icon}<span className="text-xs font-semibold uppercase tracking-wide">{label}</span>
      </div>
      <p className="tabular mt-3 text-2xl font-extrabold tracking-tight">{value}</p>
      {sub && <div className={highlight ? 'mt-1 text-xs text-brand-100' : 'mt-1 text-xs text-ink-500'}>{sub}</div>}
    </div>
  )
}

export function StatCards({ s }: { s: Summary }) {
  const next = s.next_instalment
  const days = next ? daysUntil(next.due) : null
  return (
    <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
      <Stat icon={<Wallet className="size-4" />} label="Earned this year" value={formatLKR(s.total_lkr)}
        sub={`${s.entries} payments · ${s.months_elapsed} of 12 months`} />
      <Stat icon={<TrendingUp className="size-4" />} label="Projected full year" value={formatLKR(s.projected_full_year_lkr)}
        sub={`Expenses so far ${formatLKR(s.expenses_lkr)}`} />
      <Stat highlight icon={<Landmark className="size-4" />} label="Estimated tax" value={formatLKR(s.projected_tax)}
        sub={`${s.effective_rate_pct}% effective · ${formatLKR(s.tax_on_income_so_far)} on income so far`} />
      <Stat icon={<CalendarClock className="size-4" />} label="Next instalment"
        value={next ? formatLKR(next.amount) : '—'}
        sub={next
          ? <span className={days !== null && days <= 30 ? 'font-semibold text-gold-600' : ''}>
              Due {formatDate(next.due)} · {days} days
            </span>
          : `Return due ${formatDate(s.return_due)}`} />
    </div>
  )
}
