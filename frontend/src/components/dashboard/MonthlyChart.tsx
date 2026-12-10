// Bar chart of income per month, April → March (the Sri Lankan tax year).

import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import type { Summary } from '../../types'
import { formatLKR, monthShort } from '../../lib/format'

const compact = (n: number) =>
  n >= 1_000_000 ? `${(n / 1_000_000).toFixed(1)}M` : n >= 1000 ? `${Math.round(n / 1000)}k` : `${n}`

export function MonthlyChart({ s }: { s: Summary }) {
  const data = s.by_month.map((m) => ({ month: monthShort(m.month), amount: m.amount_lkr }))
  return (
    <div className="h-64" role="img" aria-label="Income per month for the tax year">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={data} margin={{ top: 8, right: 4, left: 4, bottom: 0 }}>
          <CartesianGrid vertical={false} stroke="#eceeec" />
          <XAxis dataKey="month" tickLine={false} axisLine={false} tick={{ fill: '#6b7773', fontSize: 12 }} />
          <YAxis tickFormatter={compact} tickLine={false} axisLine={false} width={44} tick={{ fill: '#6b7773', fontSize: 12 }} />
          <Tooltip
            cursor={{ fill: '#eef8f5' }}
            formatter={(v) => [formatLKR(Number(v)), 'Income']}
            contentStyle={{ borderRadius: 12, border: '1px solid #eceeec', fontFamily: 'inherit' }}
          />
          <Bar dataKey="amount" fill="#157361" radius={[6, 6, 0, 0]} maxBarSize={36} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  )
}
