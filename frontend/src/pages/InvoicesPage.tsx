// Upload an invoice image → the AI reads it → you check the numbers → save to your ledger.

import { CheckCircle2, CircleAlert, FileSearch, Trash2 } from 'lucide-react'
import { useConfirmInvoice, useDeleteInvoice, useInvoices, useUploadInvoice } from '../api/queries'
import { Dropzone } from '../components/invoices/Dropzone'
import { IncomeForm } from '../components/dashboard/IncomeSection'
import { Badge, Button, Card, EmptyState, ErrorText, Spinner } from '../components/ui'
import { CURRENCIES, formatDate, formatMoney, todayISO } from '../lib/format'
import type { Invoice } from '../types'

function ReviewCard({ inv }: { inv: Invoice }) {
  const confirmInv = useConfirmInvoice()
  const del = useDeleteInvoice()
  const lowConfidence = (inv.confidence ?? 0) < 0.7

  // Pre-fill the form with what the AI read; the user corrects anything wrong
  const initial = {
    received_on: inv.invoice_date && inv.invoice_date <= todayISO() ? inv.invoice_date : todayISO(),
    client: inv.client ?? '',
    amount: inv.total_amount ?? '',
    currency: inv.currency && CURRENCIES.includes(inv.currency) ? inv.currency : 'USD',
    is_foreign: inv.looks_foreign ?? true,
    remitted_via_sl_bank: true,
  }

  return (
    <Card
      title={<span className="flex items-center gap-2"><FileSearch className="size-4 text-brand-600" /> Check what we read</span>}
      action={<Badge tone={lowConfidence ? 'gold' : 'brand'}>
        {Math.round((inv.confidence ?? 0) * 100)}% confident
      </Badge>}
    >
      <p className="mb-4 text-sm text-ink-500">
        From <span className="font-semibold text-ink-700">{inv.original_filename}</span>
        {inv.invoice_number && <> · invoice {inv.invoice_number}</>}
        {inv.client_country && <> · {inv.client_country}</>}.
        {lowConfidence && <span className="font-semibold text-gold-600"> The image was hard to read — please double-check the numbers.</span>}
      </p>
      <IncomeForm
        initial={initial}
        submitLabel="Looks right — save to ledger"
        busy={confirmInv.isPending}
        error={confirmInv.error}
        onSubmit={(body) => confirmInv.mutate({ id: inv.id, body })}
      />
      <Button variant="ghost" className="mt-2" onClick={() => del.mutate(inv.id)}>Discard</Button>
    </Card>
  )
}

function InvoiceRow({ inv }: { inv: Invoice }) {
  const del = useDeleteInvoice()
  return (
    <li className="flex items-center gap-3 py-3 text-sm">
      {inv.status === 'confirmed'
        ? <CheckCircle2 className="size-5 shrink-0 text-brand-600" aria-label="Saved" />
        : <CircleAlert className="size-5 shrink-0 text-red-600" aria-label="Failed" />}
      <div className="min-w-0 flex-1">
        <p className="truncate font-semibold">{inv.client ?? inv.original_filename}</p>
        <p className="text-xs text-ink-500">
          {inv.status === 'failed' ? `Couldn't read: ${inv.error}` : `Saved · ${formatDate(inv.created_at.slice(0, 10))}`}
        </p>
      </div>
      {inv.total_amount && inv.currency && <span className="tabular font-semibold">{formatMoney(inv.total_amount, inv.currency)}</span>}
      <Button variant="danger" className="px-1.5" aria-label="Delete invoice" onClick={() => del.mutate(inv.id)}><Trash2 className="size-4" /></Button>
    </li>
  )
}

export function InvoicesPage() {
  const invoices = useInvoices()
  const upload = useUploadInvoice()
  const pending = invoices.data?.filter((i) => i.status === 'extracted') ?? []
  const done = invoices.data?.filter((i) => i.status !== 'extracted') ?? []

  return (
    <div className="mx-auto max-w-3xl space-y-6">
      <header>
        <h1 className="text-3xl font-extrabold tracking-tight">Invoices</h1>
        <p className="mt-1 text-ink-500">Snap a photo of an invoice or payment receipt. The AI reads it; you check it before anything is saved.</p>
      </header>

      <Dropzone busy={upload.isPending} onFile={(f) => upload.mutate(f)} />
      <ErrorText error={upload.error} />

      {invoices.isLoading && <Spinner />}
      {pending.map((inv) => <ReviewCard key={inv.id} inv={inv} />)}

      <Card title="History">
        {done.length
          ? <ul className="divide-y divide-ink-100">{done.map((inv) => <InvoiceRow key={inv.id} inv={inv} />)}</ul>
          : <EmptyState icon={<FileSearch className="size-8" />} title="No invoices yet">Your saved and failed uploads will show here.</EmptyState>}
      </Card>
    </div>
  )
}
