import { useQuery } from '@tanstack/react-query'
import { BarChart3, Car, Wrench, CreditCard, FileText, LayoutDashboard, LogOut, Menu, Moon, Settings, Sparkles, Sun, Users, X } from 'lucide-react'
import { useEffect, useState } from 'react'
import { NavLink, Outlet, useLocation } from 'react-router-dom'
import { get, type Health } from '@/api/endpoints'
import { ErrorBoundary } from '@/components/ErrorBoundary'
import { useAuth } from '@/lib/auth'
import { cn } from '@/lib/utils'

const NAV = [
  { to: '/', label: 'Dashboard', icon: LayoutDashboard },
  { to: '/vehicles', label: 'Vehicles', icon: Car },
  { to: '/customers', label: 'Customers', icon: Users },
  { to: '/rentals', label: 'Rentals', icon: FileText },
  { to: '/payments', label: 'Payments', icon: CreditCard },
  { to: '/maintenance', label: 'Maintenance', icon: Wrench },
  { to: '/ai', label: 'AI Intelligence', icon: Sparkles },
  { to: '/reports', label: 'Reports', icon: BarChart3 },
  { to: '/settings', label: 'Settings', icon: Settings },
]

export function useTheme() {
  const [dark, setDark] = useState(() => document.documentElement.classList.contains('dark'))
  const toggle = () => {
    const next = !dark
    document.documentElement.classList.toggle('dark', next)
    try { localStorage.setItem('theme', next ? 'dark' : 'light') } catch { /* storage unavailable */ }
    setDark(next)
  }
  return { dark, toggle }
}

function Sidebar({ onNavigate }: { onNavigate?: () => void }) {
  return (
    <nav className="flex h-full flex-col bg-sidebar text-sidebar-foreground" aria-label="Main">
      <div className="flex items-center gap-2.5 px-5 py-5">
        <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-primary text-primary-foreground"><Car className="h-5 w-5" /></div>
        <div className="leading-tight"><p className="text-sm font-semibold text-white">FleetPilot</p><p className="text-[11px] text-sidebar-foreground/70">Rental Management</p></div>
      </div>
      <ul className="flex-1 space-y-0.5 px-3 py-2">
        {NAV.map(({ to, label, icon: Icon }) => (
          <li key={to}>
            <NavLink to={to} end={to === '/'} onClick={onNavigate}
              className={({ isActive }) => cn('flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition-colors',
                isActive ? 'bg-white/10 text-white' : 'hover:bg-white/5 hover:text-white')}>
              <Icon className="h-4 w-4" />{label}
              {to === '/ai' && <span className="ml-auto rounded bg-primary/90 px-1.5 py-0.5 text-[10px] font-semibold text-primary-foreground">AI</span>}
            </NavLink>
          </li>
        ))}
      </ul>
      <p className="px-5 pb-4 text-[11px] text-sidebar-foreground/50">3-tier · React · FastAPI · Supabase</p>
    </nav>
  )
}

export default function AppLayout() {
  const { email, logout } = useAuth()
  const { dark, toggle } = useTheme()
  const [open, setOpen] = useState(false)
  const loc = useLocation()
  useEffect(() => { setOpen(false) }, [loc.pathname])
  const health = useQuery({ queryKey: ['health'], queryFn: () => get<Health>('/api/health'), refetchInterval: 60000, retry: 1 })

  return (
    <div className="min-h-screen lg:grid lg:grid-cols-[250px_1fr]">
      <aside className="no-print sticky top-0 hidden h-screen lg:block"><Sidebar /></aside>
      {open && (
        <div className="fixed inset-0 z-40 lg:hidden">
          <div className="absolute inset-0 bg-slate-950/50" onClick={() => setOpen(false)} />
          <div className="relative h-full w-64"><Sidebar onNavigate={() => setOpen(false)} /></div>
        </div>
      )}
      <div className="min-w-0">
        <header className="no-print sticky top-0 z-30 flex h-14 items-center gap-3 border-b bg-background/85 px-4 backdrop-blur sm:px-6">
          <button className="rounded-md p-2 hover:bg-muted lg:hidden" onClick={() => setOpen((o) => !o)} aria-label="Toggle menu">{open ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}</button>
          <div className="ml-auto flex items-center gap-2 sm:gap-3">
            <span className={cn('hidden items-center gap-1.5 rounded-full border px-2.5 py-1 text-xs sm:flex', health.data?.database ? 'text-success' : 'text-warning')} title="Backend and database status">
              <span className={cn('h-1.5 w-1.5 rounded-full', health.data?.database ? 'bg-success' : health.isError ? 'bg-danger' : 'bg-warning')} />
              {health.isLoading ? 'Connecting…' : health.data?.database ? 'API · DB online' : 'API unreachable'}
            </span>
            <span className="hidden items-center gap-1.5 rounded-full border px-2.5 py-1 text-xs text-muted-foreground sm:flex" title="AI provider status">
              <Sparkles className="h-3 w-3" />{health.data?.ai.configured ? 'AI: LLM online' : 'AI: rule-based mode'}
            </span>
            <button onClick={toggle} className="rounded-md p-2 text-muted-foreground hover:bg-muted" aria-label="Toggle dark mode">{dark ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}</button>
            <span className="hidden max-w-[160px] truncate text-xs text-muted-foreground md:block">{email}</span>
            <button onClick={logout} className="flex items-center gap-1.5 rounded-md px-2 py-1.5 text-sm text-muted-foreground hover:bg-muted"><LogOut className="h-4 w-4" /><span className="hidden sm:inline">Sign out</span></button>
          </div>
        </header>
        <main className="mx-auto w-full max-w-[1400px] px-4 py-6 sm:px-6"><ErrorBoundary key={loc.pathname}><Outlet /></ErrorBoundary></main>
      </div>
    </div>
  )
}
