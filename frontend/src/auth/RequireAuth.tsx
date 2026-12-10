// Wrap private pages: shows a spinner while checking, redirects to /login if logged out.

import { Navigate, Outlet, useLocation } from 'react-router'
import { useAuth } from './AuthContext'
import { FullPageSpinner } from '../components/ui'

export function RequireAuth() {
  const { user, loading } = useAuth()
  const location = useLocation()
  if (loading) return <FullPageSpinner />
  if (!user) return <Navigate to="/login" replace state={{ from: location.pathname }} />
  return <Outlet />
}
