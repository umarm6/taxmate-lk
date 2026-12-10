// Login and Register pages share one layout (AuthShell).

import { useState, type FormEvent, type ReactNode } from 'react'
import { Link, Navigate, useLocation, useNavigate } from 'react-router'
import { useAuth } from '../auth/AuthContext'
import { Logo } from '../components/Layout'
import { Button, ErrorText, Field, Input } from '../components/ui'

function AuthShell({ title, subtitle, children }: { title: string; subtitle: string; children: ReactNode }) {
  return (
    <div className="grid min-h-full lg:grid-cols-2">
      <div className="flex flex-col justify-center px-6 py-12 sm:px-12">
        <div className="mx-auto w-full max-w-sm space-y-8">
          <Logo />
          <div>
            <h1 className="text-2xl font-extrabold tracking-tight">{title}</h1>
            <p className="mt-1 text-sm text-ink-500">{subtitle}</p>
          </div>
          {children}
        </div>
      </div>
      {/* Brand panel (hidden on small screens) */}
      <div className="relative hidden overflow-hidden bg-brand-900 p-12 text-white lg:flex lg:flex-col lg:justify-end">
        <div className="absolute -right-24 -top-24 size-96 rounded-full bg-brand-600/40" />
        <div className="absolute right-24 top-40 size-40 rounded-full bg-gold-400/20" />
        <p className="relative text-3xl font-extrabold leading-tight">
          Freelance income from abroad?<br />Know your tax before the IRD asks.
        </p>
        <ul className="relative mt-6 space-y-2 text-brand-100">
          <li>• 6% / 15% freelancer rates, calculated for you</li>
          <li>• Snap an invoice — AI reads it into your ledger</li>
          <li>• Ask in English, සිංහල or தமிழ்</li>
        </ul>
      </div>
    </div>
  )
}

export function LoginPage() {
  const { user, login } = useAuth()
  const navigate = useNavigate()
  const from = (useLocation().state as { from?: string } | null)?.from ?? '/'
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState<unknown>(null)
  const [busy, setBusy] = useState(false)

  if (user) return <Navigate to={from} replace />

  const submit = async (e: FormEvent) => {
    e.preventDefault()
    setBusy(true)
    setError(null)
    try {
      await login(email, password)
      navigate(from, { replace: true })
    } catch (err) {
      setError(err)
    } finally {
      setBusy(false)
    }
  }

  return (
    <AuthShell title="Welcome back" subtitle="Log in to see your income and tax for the year.">
      <form onSubmit={submit} className="space-y-4">
        <Field label="Email"><Input type="email" autoComplete="email" required value={email} onChange={(e) => setEmail(e.target.value)} /></Field>
        <Field label="Password"><Input type="password" autoComplete="current-password" required value={password} onChange={(e) => setPassword(e.target.value)} /></Field>
        <ErrorText error={error} />
        <Button type="submit" loading={busy} className="w-full">Log in</Button>
      </form>
      <p className="text-sm text-ink-500">New here? <Link to="/register" className="font-semibold text-brand-700 underline">Create an account</Link></p>
    </AuthShell>
  )
}

export function RegisterPage() {
  const { user, register } = useAuth()
  const navigate = useNavigate()
  const [form, setForm] = useState({ fullName: '', email: '', password: '' })
  const [error, setError] = useState<unknown>(null)
  const [busy, setBusy] = useState(false)

  if (user) return <Navigate to="/" replace />
  const set = (k: keyof typeof form) => (e: React.ChangeEvent<HTMLInputElement>) => setForm({ ...form, [k]: e.target.value })

  const submit = async (e: FormEvent) => {
    e.preventDefault()
    setBusy(true)
    setError(null)
    try {
      await register(form.fullName, form.email, form.password)
      navigate('/', { replace: true })
    } catch (err) {
      setError(err)
    } finally {
      setBusy(false)
    }
  }

  return (
    <AuthShell title="Create your account" subtitle="Free, private, and your data stays yours.">
      <form onSubmit={submit} className="space-y-4">
        <Field label="Full name"><Input required autoComplete="name" value={form.fullName} onChange={set('fullName')} /></Field>
        <Field label="Email"><Input type="email" required autoComplete="email" value={form.email} onChange={set('email')} /></Field>
        <Field label="Password" hint="At least 8 characters"><Input type="password" required minLength={8} autoComplete="new-password" value={form.password} onChange={set('password')} /></Field>
        <ErrorText error={error} />
        <Button type="submit" loading={busy} className="w-full">Create account</Button>
      </form>
      <p className="text-sm text-ink-500">Already registered? <Link to="/login" className="font-semibold text-brand-700 underline">Log in</Link></p>
    </AuthShell>
  )
}
