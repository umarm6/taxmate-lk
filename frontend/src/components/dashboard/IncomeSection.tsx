// Income ledger: an "add payment" form and the table of payments for the year.

import { useState, type FormEvent } from 'react'
import { Bot, FileText, Plus, ReceiptText, Trash2 } from 'lucide-react'
import { useAddIncome, useDeleteIncome } from '../../api/queries'
import { CURRENCIES, formatDate, formatLKR, formatMoney, todayISO } from '../../lib/format'
import type { IncomeEntry, IncomeInput } from '../../types'
import { Badge, Button, Card, EmptyState, ErrorText, Field, Input, Select } from '../ui'

const EMPTY: IncomeInput = {
  received_on: todayISO(), client: '', amount: '', currency: 'USD',
  is_foreign: true, remitted_via_sl_bank: true,
}

export function IncomeForm({ initial = EMPTY, submitLabel = 'Save payment', onSubmit, busy, error }: {
  initial?: IncomeInput
  submitLabel?: string
  onSubmit: (v: IncomeInput) => void
  busy?: boolean
  error?: unknown
}) {
  const [v, setV] = useState<IncomeInput>(initial)
  const set = <K extends keyof IncomeInput>(k: K, value: IncomeInput[K]) => setV({ ...v, [k]: value })
  const submit = (e: FormEvent) => { e.preventDefault(); onSubmit(v) }

  return (
    <form onSubmit={submit} className="space-y-4">
      <div className="grid gap-3 sm:grid-cols-2">
        <Field label="Client"><Input required value={v.client} onChange={(e) => set('client', e.target.value)} placeholder="e.g. Northwind Studio (UK)" /></Field>
        <Field label="Date received"><Input type="date" required max={todayISO()} value={v.received_on} onChange={(e) => set('received_on', e.target.value)} /></Field>
        <Field label="Amount"><Input required inputMode="decimal" pattern="\d+(\.\d{1,2})?" value={v.amount} onChange={(e) => set('amount', e.target.value)} placeholder="1900.00" /></Field>
        <Field label="Currency">
          <Select value={v.currency} onChange={(e) => set('currency', e.target.value)}>
            {CURRENCIES.map((c) => <option key={c}>{c}</option>)}
          </Select>
        </Field>
      </div>
      <div className="space-y-2 text-sm">
        <label className="flex items-center gap-2"><input type="checkbox" className="accent-brand-600" checked={v.is_foreign} onChange={(e) => set('is_foreign', e.target.checked)} /> Client is outside Sri Lanka</label>
        <label className="flex items-center gap-2"><input type="checkbox" className="accent-brand-600" checked={v.remitted_via_sl_bank} onChange={(e) => set('remitted_via_sl_bank', e.target.checked)} /> Paid into a Sri Lankan bank account <span className="text-ink-500">(needed for the 15% cap)</span></label>
      </div>
      <ErrorText error={error} />
      <Button type="submit" loading={busy}>{submitLabel}</Button>
    </form>
  )
}

const SOURCE_ICON = { manual: null, invoice: <FileText className="size-3" />, chat: <Bot className="size-3" /> }

function IncomeTable({ rows }: { rows: IncomeEntry[] }) {
  const del = useDeleteIncome()
  return (
    <div className="relative -mx-5 overflow-x-auto">  {/* relative: keeps the sr-only header text inside the scroll box */}
      <table className="w-full min-w-[640px] text-sm">
        <thead>
          <tr className="border-b border-ink-100 text-left text-xs uppercase tracking-wide text-ink-500">
            <th className="px-5 py-2 font-semibold">Date</th>
            <th className="px-2 py-2 font-semibold">Client</th>
            <th className="px-2 py-2 text-right font-semibold">Amount</th>
            <th className="px-2 py-2 text-right font-semibold">LKR</th>
            <th className="px-2 py-2 font-semibold">Tax treatment</th>
            <th className="px-5 py-2"><span className="sr-only">Actions</span></th>
          </tr>
        </thead>
        <tbody>
          {rows.map((r) => (
            <tr key={r.id} className="border-b border-ink-100 last:border-0 hover:bg-paper">
              <td className="whitespace-nowrap px-5 py-2.5 text-ink-700">{formatDate(r.received_on)}</td>
              <td className="px-2 py-2.5">
                <span className="font-semibold">{r.client}</span>
                {r.source !== 'manual' && <span className="ml-2"><Badge>{SOURCE_ICON[r.source]} {r.source}</Badge></span>}
              </td>
              <td className="tabular whitespace-nowrap px-2 py-2.5 text-right text-ink-700">{formatMoney(r.amount, r.currency)}</td>
              <td className="tabular whitespace-nowrap px-2 py-2.5 text-right font-semibold">{formatLKR(r.amount_lkr)}</td>
              <td className="px-2 py-2.5">
                {r.is_foreign && r.remitted_via_sl_bank
                  ? <Badge tone="brand">6% / 15%</Badge>
                  : <Badge tone="gold">Normal rates</Badge>}
              </td>
              <td className="px-5 py-2.5 text-right">
                <Button variant="danger" className="px-2" aria-label={`Delete payment from ${r.client}`}
                  onClick={() => confirm(`Delete the payment from ${r.client}?`) && del.mutate(r.id)}>
                  <Trash2 className="size-4" />
                </Button>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

export function IncomeSection({ rows }: { rows: IncomeEntry[] }) {
  const [open, setOpen] = useState(false)
  const add = useAddIncome()
  return (
    <Card
      title="Income"
      action={<Button variant={open ? 'secondary' : 'primary'} onClick={() => setOpen(!open)}>{open ? 'Close' : <><Plus className="size-4" /> Add payment</>}</Button>}
    >
      {open && (
        <div className="mb-6 rounded-xl bg-paper p-4">
          <IncomeForm busy={add.isPending} error={add.error}
            onSubmit={(v) => add.mutate(v, { onSuccess: () => setOpen(false) })} />
        </div>
      )}
      {rows.length
        ? <IncomeTable rows={rows} />
        : <EmptyState icon={<ReceiptText className="size-8" />} title="No payments this tax year yet">
            Add one here, upload an invoice, or tell TaxMate in the chat.
          </EmptyState>}
    </Card>
  )
}
