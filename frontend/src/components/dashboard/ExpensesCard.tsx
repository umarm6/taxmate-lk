// Deductible expenses: a compact add form + list. They reduce the tax estimate.

import { useState, type FormEvent } from 'react'
import { Trash2 } from 'lucide-react'
import { useAddExpense, useDeleteExpense } from '../../api/queries'
import { CATEGORY_LABELS, formatDate, formatLKR, todayISO } from '../../lib/format'
import type { Expense } from '../../types'
import { Button, Card, ErrorText, Input, Select } from '../ui'

export function ExpensesCard({ rows }: { rows: Expense[] }) {
  const add = useAddExpense()
  const del = useDeleteExpense()
  const [v, setV] = useState({ spent_on: todayISO(), category: 'software', description: '', amount_lkr: '' })
  const total = rows.reduce((sum, r) => sum + r.amount_lkr, 0)

  const submit = (e: FormEvent) => {
    e.preventDefault()
    add.mutate({ ...v, amount_lkr: Number(v.amount_lkr) },
      { onSuccess: () => setV({ ...v, description: '', amount_lkr: '' }) })
  }

  return (
    <Card title="Expenses" action={<span className="tabular text-sm font-semibold text-ink-700">{formatLKR(total)}</span>}>
      <form onSubmit={submit} className="space-y-2">
        <div className="grid grid-cols-2 gap-2">
          <Select aria-label="Category" value={v.category} onChange={(e) => setV({ ...v, category: e.target.value })}>
            {Object.entries(CATEGORY_LABELS).map(([k, label]) => <option key={k} value={k}>{label}</option>)}
          </Select>
          <Input aria-label="Date" type="date" max={todayISO()} required value={v.spent_on} onChange={(e) => setV({ ...v, spent_on: e.target.value })} />
        </div>
        <div className="flex gap-2">
          <Input aria-label="Description" placeholder="e.g. Figma" value={v.description} onChange={(e) => setV({ ...v, description: e.target.value })} />
          <Input aria-label="Amount in LKR" required inputMode="numeric" pattern="\d+" placeholder="Rs." className="w-28" value={v.amount_lkr} onChange={(e) => setV({ ...v, amount_lkr: e.target.value })} />
          <Button type="submit" loading={add.isPending}>Add</Button>
        </div>
        <ErrorText error={add.error} />
      </form>

      <ul className="mt-4 divide-y divide-ink-100">
        {rows.slice(0, 8).map((r) => (
          <li key={r.id} className="flex items-center gap-3 py-2 text-sm">
            <div className="min-w-0 flex-1">
              <p className="truncate font-semibold">{r.description || CATEGORY_LABELS[r.category]}</p>
              <p className="text-xs text-ink-500">{CATEGORY_LABELS[r.category]} · {formatDate(r.spent_on)}</p>
            </div>
            <span className="tabular font-semibold">{formatLKR(r.amount_lkr)}</span>
            <Button variant="danger" className="px-1.5" aria-label="Delete expense" onClick={() => del.mutate(r.id)}><Trash2 className="size-4" /></Button>
          </li>
        ))}
        {!rows.length && <li className="py-3 text-sm text-ink-500">Platform fees, software and internet are usually deductible.</li>}
      </ul>
    </Card>
  )
}
