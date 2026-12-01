import { AlertTriangle, FileBarChart, Info, Lightbulb, Sparkles, TrendingUp } from 'lucide-react'
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { useInsights } from '@/api/useInsights'
import { Badge, StatusBadge } from '../ui/badge'
import { Button } from '../ui/button'
import { Card, CardBody, CardHeader } from '../ui/card'
import { EmptyState, Skeleton } from '../ui/feedback'
import { Table, Td, Th, Tr } from '../ui/table'
import { AiModeBadge } from './AiModeBadge'
import { fmtDate, inr } from '@/lib/utils'

const tip = { background: 'var(--card)', border: '1px solid var(--border)', borderRadius: 10, fontSize: 12, color: 'var(--foreground)' }
const axis = { fontSize: 11, fill: 'var(--muted-foreground)' }

export function InsightsTab() {
  const { data, generate, isPending } = useInsights()
  return (
    <div className="space-y-4">
      <Card className="flex flex-wrap items-center justify-between gap-3 p-5">
        <div><h3 className="font-semibold">AI business report</h3><p className="text-sm text-muted-foreground">Analyses revenue, utilisation, customers, maintenance spend and service risk from your live database.</p></div>
        <div className="flex items-center gap-2">{data && <AiModeBadge mode={data.mode} />}<Button onClick={generate} loading={isPending}><Sparkles className="h-4 w-4" />{data ? 'Regenerate report' : 'Generate AI Business Report'}</Button></div>
      </Card>
      {isPending && !data ? <div className="space-y-3"><Skeleton className="h-20" /><Skeleton className="h-40" /></div>
        : !data ? <Card><EmptyState icon={<FileBarChart className="h-5 w-5" />} title="No report yet" description="Press “Generate AI Business Report” to analyse your business data." /></Card> : (<>
          <Card className="p-5"><p className="text-sm leading-relaxed">{data.report.summary}</p><p className="mt-2 text-xs text-muted-foreground">Generated {fmtDate(data.generated_at)}. {data.disclaimer}</p></Card>
          <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-3">{data.report.insights.map((i) => (
            <Card key={i.title} className="animate-in p-4"><p className="flex items-center gap-2 text-sm font-semibold">{i.type === 'positive' ? <TrendingUp className="h-4 w-4 text-success" /> : i.type === 'warning' ? <AlertTriangle className="h-4 w-4 text-warning" /> : <Info className="h-4 w-4 text-info" />}{i.title}</p>
              <p className="mt-1.5 text-sm leading-relaxed text-muted-foreground">{i.detail}</p></Card>))}</div>
          <Card><CardHeader title={<span className="flex items-center gap-2"><Lightbulb className="h-4 w-4 text-warning" />Recommendations</span>} />
            <ul className="divide-y">{data.report.recommendations.map((r) => <li key={r} className="px-5 py-3 text-sm">{r}</li>)}</ul></Card>
          <div className="grid gap-4 xl:grid-cols-2">
            <Card><CardHeader title="Utilisation by category" description="Share of the last 90 days vehicles were rented" /><CardBody>
              <div className="h-60" role="img" aria-label="Utilisation by vehicle type"><ResponsiveContainer width="100%" height="100%"><BarChart data={data.aggregates.utilisation_by_type.map((u) => ({ ...u, pct: Math.round(u.avg_utilisation_90d * 100) }))}>
                <CartesianGrid strokeDasharray="3 3" stroke="var(--border)" vertical={false} /><XAxis dataKey="type" tick={axis} axisLine={false} tickLine={false} /><YAxis unit="%" tick={axis} axisLine={false} tickLine={false} width={44} />
                <Tooltip contentStyle={tip} cursor={{ fill: 'var(--muted)' }} formatter={(v) => [`${v}%`, 'Utilisation']} /><Bar dataKey="pct" fill="var(--chart-2)" radius={[6, 6, 0, 0]} /></BarChart></ResponsiveContainer></div></CardBody></Card>
            <Card><CardHeader title="Outlook (statistical estimate)" description="Not a trained forecasting model" /><CardBody>
              {data.aggregates.outlook.sufficient_data ? (<div className="space-y-4">
                <div className="grid grid-cols-2 gap-3"><div className="rounded-lg bg-muted/60 p-3"><p className="text-xs text-muted-foreground">Expected bookings next month</p><p className="mt-1 text-xl font-semibold tabular-nums">{data.aggregates.outlook.expected_bookings_next_month}</p></div>
                  <div className="rounded-lg bg-muted/60 p-3"><p className="text-xs text-muted-foreground">Expected revenue next month</p><p className="mt-1 text-xl font-semibold tabular-nums">{inr(data.aggregates.outlook.expected_revenue_next_month)}</p></div></div>
                <div className="flex flex-wrap gap-2">{data.aggregates.outlook.demand_by_category?.map((c) => <Badge key={c.type} tone="primary">{c.type} {c.share_pct}%</Badge>)}</div>
                <p className="text-xs text-muted-foreground">{data.aggregates.outlook.method}. {data.aggregates.outlook.accuracy}</p></div>)
                : <p className="text-sm text-muted-foreground">{data.aggregates.outlook.note} Insufficient history, so no estimate is shown.</p>}</CardBody></Card>
          </div>
          <Card><CardHeader title="Maintenance risk indicators" description="Based on service dates, usage and damage reports. A scheduling indicator, not a mechanical failure prediction." />
            {data.aggregates.maintenance_risk.length === 0 ? <EmptyState title="No vehicles flagged" /> : (
              <Table><thead><tr><Th>Vehicle</Th><Th>Risk</Th><Th>Reasons</Th><Th>Last service</Th><Th>Suggested inspection</Th></tr></thead>
                <tbody>{data.aggregates.maintenance_risk.slice(0, 12).map((m) => (<Tr key={m.vehicle_id}><Td className="font-medium">{m.vehicle}<p className="text-xs font-normal text-muted-foreground">{m.plate_number}</p></Td><Td><StatusBadge status={m.risk_level} /></Td>
                  <Td className="max-w-sm text-xs text-muted-foreground">{m.reasons.join(' · ')}</Td><Td className="whitespace-nowrap">{fmtDate(m.last_service_date)}</Td><Td className="whitespace-nowrap">{fmtDate(m.suggested_inspection_date)}</Td></Tr>))}</tbody></Table>)}</Card>
        </>)}
    </div>
  )
}
