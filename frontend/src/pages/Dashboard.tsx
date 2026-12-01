import { useQuery } from '@tanstack/react-query'
import { AlertTriangle, Car, CheckCircle2, FileText, IndianRupee, Info, Sparkles, TrendingUp, Users, Wallet } from 'lucide-react'
import { Link } from 'react-router-dom'
import { Area, AreaChart, Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { errorMessage } from '@/api/client'
import { get } from '@/api/endpoints'
import type { Dashboard as DashboardData } from '@/api/types'
import { useInsights } from '@/api/useInsights'
import { AiModeBadge } from '@/components/ai/AiModeBadge'
import { StatusBadge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Card, CardBody, CardHeader } from '@/components/ui/card'
import { EmptyState, ErrorState, PageHeader, Skeleton, StatCard } from '@/components/ui/feedback'
import { Table, Td, Th, Tr } from '@/components/ui/table'
import { compactInr, fmtDate, inr } from '@/lib/utils'

const tooltipStyle = { background: 'var(--card)', border: '1px solid var(--border)', borderRadius: 10, fontSize: 12, color: 'var(--foreground)' }

export default function Dashboard() {
  const q = useQuery({ queryKey: ['dashboard'], queryFn: () => get<DashboardData>('/api/reports/dashboard') })
  const { data: insights, generate, isPending: genPending } = useInsights()

  if (q.isError) return <ErrorState message={errorMessage(q.error)} onRetry={() => q.refetch()} />
  const d = q.data
  const s = d?.summary

  return (
    <div>
      <PageHeader title="Dashboard" description="Live overview of your fleet, rentals and revenue." />
      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3 2xl:grid-cols-6">
        {!s ? Array.from({ length: 6 }, (_, i) => <Skeleton key={i} className="h-[116px] rounded-xl" />) : (<>
          <StatCard label="Total vehicles" value={s.total_vehicles} hint={`${s.maintenance_vehicles} in maintenance`} icon={<Car className="h-4 w-4" />} />
          <StatCard label="Available now" value={s.available_vehicles} hint={`${s.rented_vehicles} currently rented`} icon={<CheckCircle2 className="h-4 w-4" />} tone="success" />
          <StatCard label="Active rentals" value={s.active_rentals} hint={`${s.reserved_rentals} reserved upcoming`} icon={<FileText className="h-4 w-4" />} tone="info" />
          <StatCard label="Customers" value={s.total_customers} icon={<Users className="h-4 w-4" />} />
          <StatCard label="Total revenue" value={compactInr(s.total_revenue)} hint={inr(s.total_revenue)} icon={<IndianRupee className="h-4 w-4" />} tone="success" />
          <StatCard label="Outstanding" value={compactInr(s.outstanding_amount)} hint="Unpaid on active and completed rentals" icon={<Wallet className="h-4 w-4" />} tone="warning" />
        </>)}
      </div>

      <div className="mt-6 grid gap-4 xl:grid-cols-3">
        <Card className="xl:col-span-2">
          <CardHeader title="Revenue trend" description="Payments collected per month, last 12 months" />
          <CardBody>
            {!d ? <Skeleton className="h-64" /> : (
              <div className="h-64" role="img" aria-label="Monthly revenue area chart">
                <ResponsiveContainer width="100%" height="100%">
                  <AreaChart data={d.revenue_trend} margin={{ left: 0, right: 8, top: 8 }}>
                    <defs><linearGradient id="rev" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stopColor="var(--chart-1)" stopOpacity={0.35} /><stop offset="100%" stopColor="var(--chart-1)" stopOpacity={0} /></linearGradient></defs>
                    <CartesianGrid strokeDasharray="3 3" stroke="var(--border)" vertical={false} />
                    <XAxis dataKey="label" tick={{ fontSize: 11, fill: 'var(--muted-foreground)' }} axisLine={false} tickLine={false} />
                    <YAxis tickFormatter={(v: number) => compactInr(v)} tick={{ fontSize: 11, fill: 'var(--muted-foreground)' }} axisLine={false} tickLine={false} width={56} />
                    <Tooltip contentStyle={tooltipStyle} formatter={(v) => [inr(Number(v)), 'Revenue']} />
                    <Area type="monotone" dataKey="revenue" stroke="var(--chart-1)" strokeWidth={2} fill="url(#rev)" />
                  </AreaChart>
                </ResponsiveContainer>
              </div>
            )}
          </CardBody>
        </Card>
        <Card>
          <CardHeader title="Rentals by vehicle type" description="All-time, excluding cancelled" />
          <CardBody>
            {!d ? <Skeleton className="h-64" /> : (
              <div className="h-64" role="img" aria-label="Rentals by vehicle type bar chart">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={d.rentals_by_type} layout="vertical" margin={{ left: 8, right: 16 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="var(--border)" horizontal={false} />
                    <XAxis type="number" tick={{ fontSize: 11, fill: 'var(--muted-foreground)' }} axisLine={false} tickLine={false} />
                    <YAxis type="category" dataKey="type" tick={{ fontSize: 11, fill: 'var(--muted-foreground)' }} axisLine={false} tickLine={false} width={72} />
                    <Tooltip contentStyle={tooltipStyle} cursor={{ fill: 'var(--muted)' }} formatter={(v) => [v, 'Rentals']} />
                    <Bar dataKey="rentals" fill="var(--chart-2)" radius={[0, 6, 6, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            )}
          </CardBody>
        </Card>
      </div>

      <div className="mt-4 grid gap-4 xl:grid-cols-3">
        <Card className="xl:col-span-2">
          <CardHeader title="Recent bookings" action={<Link to="/rentals" className="text-xs font-medium text-primary hover:underline">View all</Link>} />
          {!d ? <div className="space-y-3 p-5">{Array.from({ length: 5 }, (_, i) => <Skeleton key={i} className="h-8" />)}</div> : d.recent_rentals.length === 0 ? (
            <EmptyState title="No bookings yet" description="Create your first rental to see it here." action={<Link to="/rentals"><Button size="sm">Create rental</Button></Link>} />
          ) : (
            <Table>
              <thead><tr><Th>Customer</Th><Th>Vehicle</Th><Th>Dates</Th><Th>Amount</Th><Th>Status</Th></tr></thead>
              <tbody>{d.recent_rentals.map((r) => (
                <Tr key={r.rental_id}>
                  <Td className="font-medium">{r.customer_name}</Td>
                  <Td>{r.vehicle_brand} {r.vehicle_model}</Td>
                  <Td className="whitespace-nowrap text-muted-foreground">{fmtDate(r.rental_date)} → {fmtDate(r.return_date)}</Td>
                  <Td className="tabular-nums">{inr(r.total_amount)}</Td>
                  <Td><StatusBadge status={r.status} /></Td>
                </Tr>))}</tbody>
            </Table>
          )}
        </Card>

        <Card>
          <CardHeader title="Service alerts" description="Overdue or due within 14 days" />
          <div className="max-h-[22rem] divide-y overflow-y-auto">
            {!d ? <div className="space-y-3 p-5"><Skeleton className="h-10" /><Skeleton className="h-10" /></div> : d.service_alerts.length === 0 ? (
              <EmptyState icon={<CheckCircle2 className="h-5 w-5" />} title="All vehicles are up to date" />
            ) : d.service_alerts.map((a) => (
              <div key={a.vehicle_id} className="flex items-center justify-between gap-3 px-5 py-3">
                <div className="min-w-0"><p className="truncate text-sm font-medium">{a.brand} {a.model}</p><p className="text-xs text-muted-foreground">{a.plate_number} · due {fmtDate(a.next_service_due)}</p></div>
                {a.days_overdue == null ? <span className="text-xs text-warning">No record</span> : a.days_overdue > 0
                  ? <span className="flex shrink-0 items-center gap-1 text-xs font-medium text-danger"><AlertTriangle className="h-3 w-3" />{a.days_overdue}d overdue</span>
                  : <span className="shrink-0 text-xs font-medium text-warning">in {-a.days_overdue}d</span>}
              </div>))}
          </div>
        </Card>
      </div>

      <Card className="mt-4 overflow-hidden">
        <CardHeader title={<span className="flex items-center gap-2"><Sparkles className="h-4 w-4 text-primary" />AI business insights</span>} description="Generated from your live database figures"
          action={<div className="flex items-center gap-2">{insights && <AiModeBadge mode={insights.mode} />}
            <Button size="sm" onClick={generate} loading={genPending}><Sparkles className="h-3.5 w-3.5" />{insights ? 'Regenerate' : 'Generate AI Business Report'}</Button></div>} />
        <CardBody>
          {genPending ? <div className="space-y-2"><Skeleton className="h-5 w-2/3" /><Skeleton className="h-5" /><Skeleton className="h-5 w-4/5" /></div>
            : !insights ? <p className="text-sm text-muted-foreground">Click “Generate AI Business Report” to analyse revenue trends, utilisation, maintenance spend and more.</p>
            : (<div className="space-y-4">
              <p className="text-sm">{insights.report.summary}</p>
              <div className="grid gap-3 md:grid-cols-3">
                {insights.report.insights.slice(0, 3).map((i) => (
                  <div key={i.title} className="rounded-lg border p-3.5">
                    <p className="flex items-center gap-1.5 text-sm font-medium">{i.type === 'positive' ? <TrendingUp className="h-4 w-4 text-success" /> : i.type === 'warning' ? <AlertTriangle className="h-4 w-4 text-warning" /> : <Info className="h-4 w-4 text-info" />}{i.title}</p>
                    <p className="mt-1 text-xs leading-relaxed text-muted-foreground">{i.detail}</p>
                  </div>))}
              </div>
              <Link to="/ai" className="inline-block text-sm font-medium text-primary hover:underline">See the full report and other AI tools →</Link>
            </div>)}
        </CardBody>
      </Card>
    </div>
  )
}
