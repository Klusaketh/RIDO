import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from 'react'
import { api, setUnauthorizedHandler, TOKEN_KEY } from '@/api/client'

interface AuthCtx { email: string | null; login: (email: string, password: string) => Promise<void>; logout: () => void }
const Ctx = createContext<AuthCtx | null>(null)
const EMAIL_KEY = 'fleet_email'

export function AuthProvider({ children }: { children: ReactNode }) {
  const [email, setEmail] = useState<string | null>(() => (localStorage.getItem(TOKEN_KEY) ? localStorage.getItem(EMAIL_KEY) : null))
  const logout = useCallback(() => {
    localStorage.removeItem(TOKEN_KEY); localStorage.removeItem(EMAIL_KEY); setEmail(null)
  }, [])
  useEffect(() => { setUnauthorizedHandler(logout) }, [logout])
  const login = useCallback(async (e: string, password: string) => {
    const { data } = await api.post<{ access_token: string; email: string }>('/api/auth/login', { email: e, password })
    localStorage.setItem(TOKEN_KEY, data.access_token); localStorage.setItem(EMAIL_KEY, data.email); setEmail(data.email)
  }, [])
  const value = useMemo(() => ({ email, login, logout }), [email, login, logout])
  return <Ctx.Provider value={value}>{children}</Ctx.Provider>
}

export function useAuth() {
  const c = useContext(Ctx)
  if (!c) throw new Error('useAuth outside AuthProvider')
  return c
}
