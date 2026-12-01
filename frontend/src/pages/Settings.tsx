import { useQuery } from '@tanstack/react-query'
import { CheckCircle2, Moon, RefreshCw, Sun, XCircle } from 'lucide-react'
import { get, type Health } from '@/api/endpoints'
import { useTheme } from '@/components/layout/AppLayout'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Card, CardBody, CardHeader } from '@/components/ui/card'
import { PageHeader } from '@/components/ui/feedback'
import { useAuth } from '@/lib/auth'

const Row = ({ k, v }: { k: string; v: React.ReactNode }) => <div className="flex items-center justify-between gap-4 border-b py-3 text-sm last:border-0"><span className="text-muted-foreground">{k}</span><span className="text-right font-medium">{v}</span></div>

export default function Settings() {
  const { email, logout } = useAuth()
  const { dark, toggle } = useTheme()
  const h = useQuery({ queryKey: ['health'], queryFn: () => get<Health>('/api/health'), retry: 0 })
  const yes = <span className="inline-flex items-center gap-1 text-success"><CheckCircle2 className="h-4 w-4" />Online</span>
  const no = <span className="inline-flex items-center gap-1 text-danger"><XCircle className="h-4 w-4" />Offline</span>
  return (
    <div className="max-w-3xl">
      <PageHeader title="Settings" description="Account, appearance and system status." />
      <div className="space-y-4">
        <Card><CardHeader title="Account" /><CardBody><Row k="Signed in as" v={email} /><div className="pt-3"><Button variant="outline" onClick={logout}>Sign out</Button></div></CardBody></Card>
        <Card><CardHeader title="Appearance" /><CardBody><div className="flex items-center justify-between"><div><p className="text-sm font-medium">Theme</p><p className="text-xs text-muted-foreground">Currently {dark ? 'dark' : 'light'}</p></div><Button variant="outline" onClick={toggle}>{dark ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}Switch to {dark ? 'light' : 'dark'}</Button></div></CardBody></Card>
        <Card><CardHeader title="System status" description="Checked live against the application tier" action={<Button variant="ghost" size="sm" onClick={() => h.refetch()} loading={h.isFetching}><RefreshCw className="h-3.5 w-3.5" />Re-check</Button>} />
          <CardBody>
            <Row k="Application tier (FastAPI)" v={h.isError ? no : h.data ? yes : '…'} />
            <Row k="Data tier (PostgreSQL)" v={h.data ? (h.data.database ? yes : no) : '…'} />
            <Row k="AI provider" v={h.data ? (h.data.ai.configured ? <Badge tone="success">Gemini ({h.data.ai.model})</Badge> : <Badge tone="warning">Rule-based mode (no API key on server)</Badge>) : '…'} />
            <Row k="API endpoint" v={<code className="text-xs">{import.meta.env.VITE_API_URL || 'same origin (/api)'}</code>} />
          </CardBody></Card>
        <Card><CardHeader title="About" /><CardBody className="space-y-2 text-sm text-muted-foreground">
          <p><span className="font-medium text-foreground">Architecture:</span> React + Vite (presentation) → FastAPI (application) → Supabase PostgreSQL (data).</p>
          <p>The browser never connects to the database and never holds AI keys; every request goes through the API.</p>
          <p>Payments are simulated for demonstration; no real transaction is processed.</p></CardBody></Card>
      </div>
    </div>
  )
}
