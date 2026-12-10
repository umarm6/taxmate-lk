// The frame around every private page: sidebar navigation + content area.

import { NavLink, Outlet } from 'react-router'
import { FileText, LayoutDashboard, LogOut, MessageSquare, TriangleAlert } from 'lucide-react'
import { useAuth } from '../auth/AuthContext'
import { useHealth } from '../api/queries'
import { cx } from './ui'

const NAV = [
  { to: '/', label: 'Dashboard', icon: LayoutDashboard },
  { to: '/invoices', label: 'Invoices', icon: FileText },
  { to: '/chat', label: 'Ask TaxMate', icon: MessageSquare },
]

export function Logo() {
  return (
    <div className="flex items-center gap-2.5">
      <img src="/favicon.svg" alt="" className="size-8" />
      <span className="text-lg font-extrabold tracking-tight text-ink-900">
        TaxMate <span className="text-brand-600">LK</span>
      </span>
    </div>
  )
}

export function Layout() {
  const { user, logout } = useAuth()
  const health = useHealth()

  return (
    <div className="flex min-h-full flex-col md:flex-row">
      <aside className="flex shrink-0 flex-col gap-6 border-b border-ink-100 bg-white px-4 py-4 md:h-screen md:w-60 md:border-r md:border-b-0 md:py-6 md:sticky md:top-0">
        <Logo />
        <nav className="flex gap-1 md:flex-col" aria-label="Main">
          {NAV.map(({ to, label, icon: Icon }) => (
            <NavLink
              key={to}
              to={to}
              end={to === '/'}
              aria-label={label}
              className={({ isActive }) => cx(
                'flex items-center gap-2.5 rounded-lg px-3 py-2 text-sm font-semibold transition-colors',
                isActive ? 'bg-brand-50 text-brand-700' : 'text-ink-700 hover:bg-ink-100',
              )}
            >
              <Icon className="size-4" aria-hidden /> <span className="hidden sm:inline">{label}</span>
            </NavLink>
          ))}
        </nav>

        <div className="mt-auto hidden space-y-3 md:block">
          {health.data && !health.data.ai_configured && (
            <p className="flex gap-2 rounded-lg bg-gold-100 p-2.5 text-xs text-gold-600">
              <TriangleAlert className="size-4 shrink-0" aria-hidden />
              AI is off — add OPENROUTER_API_KEY to backend/.env
            </p>
          )}
          <div className="rounded-lg bg-paper p-3">
            <p className="truncate text-sm font-semibold">{user?.full_name}</p>
            <p className="truncate text-xs text-ink-500">{user?.email}</p>
          </div>
          <button onClick={logout} className="flex w-full items-center gap-2 rounded-lg px-3 py-2 text-sm font-semibold text-ink-700 hover:bg-ink-100">
            <LogOut className="size-4" aria-hidden /> Log out
          </button>
        </div>
      </aside>

      <main className="min-w-0 flex-1 px-4 py-6 md:px-8 md:py-8">
        <Outlet />
        <footer className="mx-auto mt-10 max-w-6xl text-xs text-ink-500">
          Estimates only, not tax advice. Rules simplified for YA 2026/27 — confirm with the{' '}
          <a className="underline" href="https://www.ird.gov.lk" target="_blank" rel="noreferrer">Inland Revenue Department</a>.
          <button onClick={logout} className="ml-3 underline md:hidden">Log out</button>
        </footer>
      </main>
    </div>
  )
}
