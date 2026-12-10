// The home page: headline numbers, monthly chart, clients, expenses and the income table.

import { useState } from 'react'
import { useAuth } from '../auth/AuthContext'
import { useExpenses, useIncome, useSummary } from '../api/queries'
import { ExpensesCard } from '../components/dashboard/ExpensesCard'
import { IncomeSection } from '../components/dashboard/IncomeSection'
import { MonthlyChart } from '../components/dashboard/MonthlyChart'
import { StatCards } from '../components/dashboard/StatCards'
import { Card, ErrorText, Select, Spinner } from '../components/ui'
import { formatLKR, recentTaxYears, taxYearOf } from '../lib/format'

export function DashboardPage() {
  const { user } = useAuth()
  const [year, setYear] = useState(taxYearOf())
  const summary = useSummary(year)
  const income = useIncome(year)
  const expenses = useExpenses(year)

  return (
    <div className="mx-auto max-w-6xl space-y-6">
      <header className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="text-sm font-semibold text-brand-600">Ayubowan, {user?.full_name.split(' ')[0]} 👋</p>
          <h1 className="text-3xl font-extrabold tracking-tight">Your tax year</h1>
        </div>
        <label className="flex items-center gap-2 whitespace-nowrap text-sm font-semibold text-ink-700">
          Year of assessment
          <Select className="w-32" value={year} onChange={(e) => setYear(e.target.value)}>
            {recentTaxYears().map((y) => <option key={y}>{y}</option>)}
          </Select>
        </label>
      </header>

      {summary.isLoading && <Spinner />}
      <ErrorText error={summary.error} />

      {summary.data && (
        <>
          <StatCards s={summary.data} />
          <div className="grid gap-6 lg:grid-cols-3">
            <Card title="Income by month" className="min-w-0 lg:col-span-2">
              <MonthlyChart s={summary.data} />
            </Card>
            <Card title="Top clients">
              <ul className="space-y-3">
                {summary.data.by_client.slice(0, 5).map((c) => {
                  const pct = summary.data.total_lkr ? (100 * c.amount_lkr) / summary.data.total_lkr : 0
                  return (
                    <li key={c.client} className="text-sm">
                      <div className="flex justify-between gap-2">
                        <span className="truncate font-semibold">{c.client}</span>
                        <span className="tabular text-ink-700">{formatLKR(c.amount_lkr)}</span>
                      </div>
                      <div className="mt-1.5 h-1.5 rounded-full bg-ink-100">
                        <div className="h-1.5 rounded-full bg-gold-400" style={{ width: `${pct}%` }} />
                      </div>
                    </li>
                  )
                })}
                {!summary.data.by_client.length && <li className="text-sm text-ink-500">No clients yet.</li>}
              </ul>
              <p className="mt-5 text-xs leading-relaxed text-ink-500">{summary.data.note}</p>
            </Card>
          </div>
        </>
      )}

      <div className="grid gap-6 lg:grid-cols-3">
        {/* min-w-0: lets the wide table scroll inside its card instead of stretching the page */}
        <div className="min-w-0 lg:col-span-2">{income.data && <IncomeSection rows={income.data.items} />}</div>
        <div className="min-w-0">{expenses.data && <ExpensesCard rows={expenses.data} />}</div>
      </div>
    </div>
  )
}
