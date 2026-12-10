// All server data goes through TanStack Query hooks:
//  - useQuery   = GET + caching + loading/error states
//  - useMutation = POST/PATCH/DELETE, then "invalidate" related queries so they refetch

import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { api } from '../lib/api'
import type {
  ChatMessage, Conversation, Expense, ExpenseInput, IncomeInput, IncomePage, Invoice, Summary,
} from '../types'

// Query keys: arrays that identify cached data. Same key = same cache entry.
export const keys = {
  summary: (year: string) => ['summary', year] as const,
  income: (year: string) => ['income', year] as const,
  expenses: (year: string) => ['expenses', year] as const,
  invoices: ['invoices'] as const,
  conversations: ['conversations'] as const,
  messages: (id: number) => ['messages', id] as const,
  health: ['health'] as const,
}

const q = (year: string) => `year=${encodeURIComponent(year)}`

// ─── Reads ───────────────────────────────────────────────────────────
export const useHealth = () =>
  useQuery({ queryKey: keys.health, queryFn: () => api<{ status: string; ai_configured: boolean }>('/api/health') })

export const useSummary = (year: string) =>
  useQuery({ queryKey: keys.summary(year), queryFn: () => api<Summary>(`/api/income/summary?${q(year)}`) })

export const useIncome = (year: string) =>
  useQuery({ queryKey: keys.income(year), queryFn: () => api<IncomePage>(`/api/income?${q(year)}&limit=200`) })

export const useExpenses = (year: string) =>
  useQuery({ queryKey: keys.expenses(year), queryFn: () => api<Expense[]>(`/api/expenses?${q(year)}`) })

export const useInvoices = () =>
  useQuery({ queryKey: keys.invoices, queryFn: () => api<Invoice[]>('/api/invoices') })

export const useConversations = () =>
  useQuery({ queryKey: keys.conversations, queryFn: () => api<Conversation[]>('/api/chat/conversations') })

export const useMessages = (id: number | null) =>
  useQuery({
    queryKey: keys.messages(id ?? 0),
    queryFn: () => api<ChatMessage[]>(`/api/chat/conversations/${id}/messages`),
    enabled: id !== null,          // don't fetch until a conversation is selected
  })

// ─── Writes ──────────────────────────────────────────────────────────
/** Ledger changes affect the table, the expenses list AND the summary cards/chart. */
function useInvalidateLedger() {
  const qc = useQueryClient()
  return () => {
    qc.invalidateQueries({ queryKey: ['income'] })
    qc.invalidateQueries({ queryKey: ['expenses'] })
    qc.invalidateQueries({ queryKey: ['summary'] })
  }
}

export function useAddIncome() {
  const invalidate = useInvalidateLedger()
  return useMutation({
    mutationFn: (body: IncomeInput) => api('/api/income', { json: body }),
    onSuccess: invalidate,
  })
}

export function useDeleteIncome() {
  const invalidate = useInvalidateLedger()
  return useMutation({
    mutationFn: (id: number) => api(`/api/income/${id}`, { method: 'DELETE' }),
    onSuccess: invalidate,
  })
}

export function useAddExpense() {
  const invalidate = useInvalidateLedger()
  return useMutation({
    mutationFn: (body: ExpenseInput) => api('/api/expenses', { json: body }),
    onSuccess: invalidate,
  })
}

export function useDeleteExpense() {
  const invalidate = useInvalidateLedger()
  return useMutation({
    mutationFn: (id: number) => api(`/api/expenses/${id}`, { method: 'DELETE' }),
    onSuccess: invalidate,
  })
}

export function useUploadInvoice() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (file: File) => {
      const form = new FormData()
      form.append('file', file)
      return api<Invoice>('/api/invoices', { form })
    },
    onSuccess: () => qc.invalidateQueries({ queryKey: keys.invoices }),
  })
}

export function useConfirmInvoice() {
  const qc = useQueryClient()
  const invalidate = useInvalidateLedger()
  return useMutation({
    mutationFn: ({ id, body }: { id: number; body: IncomeInput }) =>
      api<Invoice>(`/api/invoices/${id}/confirm`, { json: body }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: keys.invoices })
      invalidate()
    },
  })
}

export function useDeleteInvoice() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (id: number) => api(`/api/invoices/${id}`, { method: 'DELETE' }),
    onSuccess: () => qc.invalidateQueries({ queryKey: keys.invoices }),
  })
}

export function useCreateConversation() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: () => api<Conversation>('/api/chat/conversations', { method: 'POST' }),
    onSuccess: () => qc.invalidateQueries({ queryKey: keys.conversations }),
  })
}

export function useDeleteConversation() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (id: number) => api(`/api/chat/conversations/${id}`, { method: 'DELETE' }),
    onSuccess: () => qc.invalidateQueries({ queryKey: keys.conversations }),
  })
}
