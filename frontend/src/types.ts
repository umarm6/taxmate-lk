// Shapes of the JSON the FastAPI backend returns (mirrors the Pydantic schemas).

export interface User {
  id: number
  email: string
  full_name: string
  created_at: string
}

export interface IncomeEntry {
  id: number
  received_on: string
  year: string
  client: string
  description: string
  amount: string            // Decimal arrives as a string — keeps exact cents
  currency: string
  fx_rate: string
  amount_lkr: number
  is_foreign: boolean
  remitted_via_sl_bank: boolean
  source: 'manual' | 'invoice' | 'chat'
  created_at: string
  updated_at: string
}

export interface IncomePage {
  items: IncomeEntry[]
  total: number
  limit: number
  offset: number
}

export interface IncomeInput {
  received_on: string
  client: string
  description?: string
  amount: string
  currency: string
  is_foreign: boolean
  remitted_via_sl_bank: boolean
}

export interface Summary {
  year: string
  entries: number
  total_lkr: number
  foreign_remitted_lkr: number
  other_lkr: number
  expenses_lkr: number
  by_month: { month: string; amount_lkr: number }[]
  by_client: { client: string; amount_lkr: number; payments: number }[]
  months_elapsed: number
  projected_full_year_lkr: number
  tax_on_income_so_far: number
  projected_tax: number
  effective_rate_pct: number
  next_instalment: { quarter: string; due: string; amount: number } | null
  return_due: string
  note: string
}

export interface Expense {
  id: number
  spent_on: string
  year: string
  category: string
  description: string
  amount_lkr: number
}

export interface ExpenseInput {
  spent_on: string
  category: string
  description: string
  amount_lkr: number
}

export interface Invoice {
  id: number
  original_filename: string
  status: 'extracted' | 'confirmed' | 'failed'
  error: string
  client: string | null
  client_country: string | null
  invoice_number: string | null
  invoice_date: string | null
  currency: string | null
  total_amount: string | null
  looks_foreign: boolean | null
  confidence: number | null
  income_id: number | null
  created_at: string
}

export interface Conversation {
  id: number
  title: string
  created_at: string
  updated_at: string
}

export type AgentName = 'calculator' | 'rules' | 'bookkeeper'

export interface ChatMessage {
  id: number
  role: 'user' | 'assistant'
  content: string
  agent: AgentName | null
  tools: string[]
  created_at: string
}

// Events streamed by POST /api/chat/conversations/{id}/stream
export type ChatEvent =
  | { type: 'route'; agent: AgentName }
  | { type: 'tool'; name: string }
  | { type: 'token'; text: string }
  | { type: 'done'; message: ChatMessage }
  | { type: 'error'; detail: string }
