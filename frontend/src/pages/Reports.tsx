import { useQuery } from '@tanstack/react-query'
import { Download } from 'lucide-react'
import { useState } from 'react'
import { Bar, BarChart, CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { toast } from 'sonner'
import { api, errorMessage } from '@/api/client'
import { get } from '@/api/endpoints'
import type { Dashboard, Summary } from '@/api/types'
import { Button } from '@/components/ui/button'
import { Card, CardBody, CardHeader } from '@/components/ui/card'
import { EmptyState, ErrorState, PageHeader, Skeleton } from '@/components/ui/feedback'
import { Table, Td, Th, Tr } from '@/components/ui/table'
import { compactInr, inr } from '@/lib/utils'

const tip = { background: 'var(--card)', border: '1px solid var(--border)', borderRadius: 10, fontSize: 12, color: 'var(--foreground)' }
const axis = { fontSize: 11, fill: 'var(--muted-foreground)' }

export default function Reports() {
  const [busy, setBusy] = useState(false)
  const trend = useQuery({ queryKey: ['rev-trend'], queryFn: () => get<Dashboard['revenue_trend']>('/api/reports/revenue-trend') })
  const most = useQuery({ queryKey: ['most-rented'], queryFn: () => get<{ vehicle_id: number; brand: string; model: string; type: string; rentals: number; revenue: number }[]>('/api/reports/most-rented', { limit: 8 }) })
  const top = useQuery({ queryKey: ['top-customers'], queryFn: () => get<{ customer_id: number; name: string; rentals: number; total_spent: number }[]>('/api/reports/top-customers', { limit: 8 }) })
  const maint = useQuery({ queryKey: ['maint-costs'], queryFn: () => get<{ label: string; cost: number }[]>('/api/reports/maintenance-costs') })
  const sum = useQuery({ queryKey: ['summary'], queryFn: () => get<Summary>('/api/reports/summary') })
  const exportCsv = async () => {
    setBusy(true)
    try {
      const r = await api.get('/api/reports/export.csv', { responseType: 'blob' })
      const url = URL.createObjectURL(r.data); const a = document.createElement('a')
      a.href = url; a.download = 'rentals.csv'; a.click(); URL.revokeObjectURL(url); toast.success('rentals.csv downloaded')
    } catch (e) { toast.error(errorMessage(e)) } finally { setBusy(false) }
  }
  const err = trend.error || most.error || top.error || maint.error
  if (err) return <ErrorState message={errorMessage(err)} onRetry={() => { trend.refetch(); most.refetch(); top.refetch(); maint.refetch() }} />
  return (
    <div>
      <PageHeader title="Reports" description="Revenue, utilisation and customer reports from live data." actions={<Button variant="outline" onClick={exportCsv} loading={busy}><Download className="h-4 w-4" />Export rentals CSV</Button>} />
      <div className="mb-4 grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {[['Total revenue', sum.data && inr(sum.data.total_revenue)], ['Vehicles', sum.data?.total_vehicles], ['Available now', sum.data?.available_vehicles], ['Active rentals', sum.data?.active_rentals]].map(([l, v]) => (
          <div key={String(l)} className="rounded-xl border bg-card p-5"><p className="text-xs text-muted-foreground">{l}</p>{v == null ? <Skeleton className="mt-3 h-7 w-24" /> : <p className="mt-2 text-2xl font-semibold tabular-nums">{v}</p>}</div>))}
      </div>
      <div className="grid gap-4 xl:grid-cols-2">
        <Card><CardHeader title="Revenue and bookings" description="Last 12 months" /><CardBody>
          {!trend.data ? <Skeleton className="h-64" /> : <div className="h-64" role="img" aria-label="Revenue by month"><ResponsiveContainer width="100%" height="100%"><BarChart data={trend.data}><CartesianGrid strokeDasharray="3 3" stroke="var(--border)" vertical={false} /><XAxis dataKey="label" tick={axis} axisLine={false} tickLine={false} /><YAxis tickFormatter={(v: number) => compactInr(v)} tick={axis} axisLine={false} tickLine={false} width={56} /><Tooltip contentStyle={tip} cursor={{ fill: 'var(--muted)' }} formatter={(v, n) => [n === 'revenue' ? inr(Number(v)) : v, n === 'revenue' ? 'Revenue' : 'Bookings']} /><Bar dataKey="revenue" fill="var(--chart-1)" radius={[6, 6, 0, 0]} /></BarChart></ResponsiveContainer></div>}</CardBody></Card>
        <Card><CardHeader title="Maintenance spend" description="Completed work per month" /><CardBody>
          {!maint.data ? <Skeleton className="h-64" /> : <div className="h-64" role="img" aria-label="Maintenance cost by month"><ResponsiveContainer width="100%" height="100%"><LineChart data={maint.data}><CartesianGrid strokeDasharray="3 3" stroke="var(--border)" vertical={false} /><XAxis dataKey="label" tick={axis} axisLine={false} tickLine={false} /><YAxis tickFormatter={(v: number) => compactInr(v)} tick={axis} axisLine={false} tickLine={false} width={56} /><Tooltip contentStyle={tip} formatter={(v) => [inr(Number(v)), 'Cost']} /><Line type="monotone" dataKey="cost" stroke="var(--chart-3)" strokeWidth={2} dot={{ r: 3 }} /></LineChart></ResponsiveContainer></div>}</CardBody></Card>
        <Card><CardHeader title="Most rented vehicles" />
          {!most.data ? <div className="p-5"><Skeleton className="h-40" /></div> : most.data.length === 0 ? <EmptyState title="No rentals yet" /> : <Table className="min-w-0"><thead><tr><Th>Vehicle</Th><Th className="text-right">Rentals</Th><Th className="text-right">Revenue</Th></tr></thead><tbody>{most.data.map((v) => <Tr key={v.vehicle_id}><Td>{v.brand} {v.model}<span className="ml-2 text-xs text-muted-foreground">{v.type}</span></Td><Td className="text-right tabular-nums">{v.rentals}</Td><Td className="text-right tabular-nums">{inr(v.revenue)}</Td></Tr>)}</tbody></Table>}</Card>
        <Card><CardHeader title="Top customers" description="By total billed" />
          {!top.data ? <div className="p-5"><Skeleton className="h-40" /></div> : top.data.length === 0 ? <EmptyState title="No customers yet" /> : <Table className="min-w-0"><thead><tr><Th>Customer</Th><Th className="text-right">Rentals</Th><Th className="text-right">Total spent</Th></tr></thead><tbody>{top.data.map((c) => <Tr key={c.customer_id}><Td className="font-medium">{c.name}</Td><Td className="text-right tabular-nums">{c.rentals}</Td><Td className="text-right tabular-nums">{inr(c.total_spent)}</Td></Tr>)}</tbody></Table>}</Card>
      </div>
    </div>
  )
}
