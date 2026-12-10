// Who is logged in? Shared with every component through React context.

import { createContext, useCallback, useContext, useEffect, useState, type ReactNode } from 'react'
import { useQueryClient } from '@tanstack/react-query'
import { api, setUnauthorizedHandler, tokenStore } from '../lib/api'
import type { User } from '../types'

interface AuthState {
  user: User | null
  loading: boolean                 // true while we check a saved token on page load
  login: (email: string, password: string) => Promise<void>
  register: (fullName: string, email: string, password: string) => Promise<void>
  logout: () => void
}

const AuthContext = createContext<AuthState | null>(null)

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null)
  const [loading, setLoading] = useState(true)
  const queryClient = useQueryClient()

  const logout = useCallback(() => {
    tokenStore.clear()
    setUser(null)
    queryClient.clear()            // forget the previous user's cached data
  }, [queryClient])

  // On first load: if a token is saved, ask the API who it belongs to
  useEffect(() => {
    setUnauthorizedHandler(logout)        // expired token anywhere → log out
    if (!tokenStore.get()) {
      setLoading(false)
      return
    }
    api<User>('/api/auth/me')
      .then(setUser)
      .catch(() => tokenStore.clear())
      .finally(() => setLoading(false))
  }, [logout])

  const login = async (email: string, password: string) => {
    // OAuth2 login uses form fields named "username" and "password"
    const { access_token } = await api<{ access_token: string }>('/api/auth/login', {
      urlencoded: { username: email, password },
    })
    tokenStore.set(access_token)
    setUser(await api<User>('/api/auth/me'))
  }

  const register = async (fullName: string, email: string, password: string) => {
    await api('/api/auth/register', { json: { full_name: fullName, email, password } })
    await login(email, password)          // log straight in after signing up
  }

  return (
    <AuthContext.Provider value={{ user, loading, login, register, logout }}>
      {children}
    </AuthContext.Provider>
  )
}

// eslint-disable-next-line react-refresh/only-export-components
export function useAuth() {
  const ctx = useContext(AuthContext)
  if (!ctx) throw new Error('useAuth must be used inside <AuthProvider>')
  return ctx
}
