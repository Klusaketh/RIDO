import { useMutation, useQuery } from '@tanstack/react-query'
import { Award, Sparkles } from 'lucide-react'
import { useState } from 'react'
import { toast } from 'sonner'
import { errorMessage } from '@/api/client'
import { get, post } from '@/api/endpoints'
import { VEHICLE_TYPES, type Customer, type RecommendationResponse } from '@/api/types'
import { RentalWizard, type RentalDraft } from '../RentalWizard'
import { Badge } from '../ui/badge'
import { Button } from '../ui/button'
import { Card, CardBody, CardHeader } from '../ui/card'
import { EmptyState } from '../ui/feedback'
import { Field, Input, Select } from '../ui/form'
import { AiModeBadge } from './AiModeBadge'
import { fmtDate, inr, todayIso } from '@/lib/utils'

const LABELS: Record<string, string> = { budget: 'Budget fit', seats: 'Seating', type: 'Vehicle type', transmission: 'Transmission', history: 'Customer history', value: 'Value for money' }

export function RecommendTab() {
  const [f, setF] = useState({ budget: '3000', passengers: '5', days: '3', type: '', transmission: '', date_from: todayIso(), customer_id: '' })
  const [book, setBook] = useState<RentalDraft | null>(null)
  const customers = useQuery({ queryKey: ['customers', ''], queryFn: () => get<Customer[]>('/api/customers') })
  const m = useMutation({
    mutationFn: () => post<RecommendationResponse>('/api/ai/recommendations', {
      budget_per_day: f.budget ? Number(f.budget) : null, passengers: f.passengers ? Number(f.passengers) : null, days: Number(f.days) || 1,
      type: f.type || null, transmission: f.transmission || null, date_from: f.date_from || null, customer_id: f.customer_id ? Number(f.customer_id) : null, limit: 5 }),
    onError: (e) => toast.error(errorMessage(e)),
  })
  const set = (k: keyof typeof f) => (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>) => setF({ ...f, [k]: e.target.value })
  const r = m.data
  return (
    <div className="grid gap-4 xl:grid-cols-[340px_1fr]">
      <Card className="h-fit"><CardHeader title="Your requirements" description="Ranked with a transparent 100-point score" />
        <CardBody className="space-y-4">
          <div className="grid grid-cols-2 gap-3"><Field label="Budget ₹/day"><Input type="number" value={f.budget} onChange={set('budget')} /></Field><Field label="Passengers"><Input type="number" value={f.passengers} onChange={set('passengers')} /></Field>
            <Field label="Days"><Input type="number" min="1" value={f.days} onChange={set('days')} /></Field><Field label="Start date"><Input type="date" min={todayIso()} value={f.date_from} onChange={set('date_from')} /></Field></div>
          <Field label="Vehicle type"><Select value={f.type} onChange={set('type')}><option value="">Any</option>{VEHICLE_TYPES.map((t) => <option key={t}>{t}</option>)}</Select></Field>
          <Field label="Transmission"><Select value={f.transmission} onChange={set('transmission')}><option value="">Any</option><option>Automatic</option><option>Manual</option></Select></Field>
          <Field label="Customer (uses rental history)" hint="Optional"><Select value={f.customer_id} onChange={set('customer_id')}><option value="">No customer</option>{customers.data?.map((c) => <option key={c.customer_id} value={c.customer_id}>{c.name}</option>)}</Select></Field>
          <Button className="w-full" onClick={() => m.mutate()} loading={m.isPending}><Sparkles className="h-4 w-4" />Recommend vehicles</Button>
        </CardBody></Card>
      <div className="space-y-3">
        {!r ? <Card><EmptyState icon={<Award className="h-5 w-5" />} title="Get ranked recommendations" description="Set your preferences and press Recommend. Only vehicles free for the whole period are considered." /></Card> : (<>
          <div className="flex flex-wrap items-center gap-2 text-xs text-muted-foreground"><AiModeBadge mode={r.mode} /><span>{r.considered} available vehicles considered · {fmtDate(r.date_from)} → {fmtDate(r.date_to)}</span></div>
          <p className="text-xs text-muted-foreground">{r.method}. The language model only writes the explanation sentence; it does not choose the ranking.</p>
          {r.note && <p className="rounded-lg bg-warning-soft px-3 py-2 text-sm text-warning">{r.note}</p>}
          {r.results.length === 0 ? <Card><EmptyState title="No suitable vehicle" description="Nothing available matches these requirements. Try other dates or relax a requirement." /></Card> : r.results.map((x, i) => (
            <Card key={x.vehicle.vehicle_id} className="animate-in p-5" >
              <div className="flex flex-wrap items-start justify-between gap-4">
                <div><div className="flex items-center gap-2"><span className="flex h-6 w-6 items-center justify-center rounded-full bg-primary-soft text-xs font-semibold text-primary">{i + 1}</span><h3 className="text-base font-semibold">{x.vehicle.brand} {x.vehicle.model}</h3><Badge tone="success">Available</Badge></div>
                  <p className="mt-1 text-sm text-muted-foreground">{x.vehicle.type} · {x.vehicle.seating_capacity} seats · {x.vehicle.transmission} · {x.vehicle.fuel_type}</p></div>
                <div className="text-right"><p className="text-2xl font-semibold tabular-nums">{x.match_score.toFixed(0)}<span className="text-sm font-normal text-muted-foreground">/100</span></p><p className="text-xs text-muted-foreground">match score</p></div>
              </div>
              <p className="mt-3 text-sm">{x.explanation}</p>
              <div className="mt-4 grid gap-x-6 gap-y-2 sm:grid-cols-2">{Object.entries(x.score_breakdown).map(([k, v]) => (
                <div key={k}><div className="flex justify-between text-xs"><span className="text-muted-foreground">{LABELS[k] ?? k}</span><span className="tabular-nums">{v}/{x.max_scores[k]}</span></div>
                  <div className="mt-1 h-1.5 rounded-full bg-muted"><div className="h-full rounded-full bg-primary" style={{ width: `${Math.min(100, (v / x.max_scores[k]) * 100)}%` }} /></div></div>))}</div>
              <div className="mt-4 flex flex-wrap items-center justify-between gap-3 border-t pt-4">
                <p className="text-sm"><span className="font-semibold tabular-nums">{inr(x.estimated_total)}</span> <span className="text-muted-foreground">for {x.days} day(s) · {inr(x.vehicle.rental_rate)}/day</span></p>
                <Button size="sm" onClick={() => setBook({ vehicle_id: x.vehicle.vehicle_id, date_from: x.date_from, date_to: x.date_to })}>Book this vehicle</Button>
              </div>
            </Card>))}
        </>)}
      </div>
      <RentalWizard open={!!book} initial={book ?? undefined} onClose={() => setBook(null)} />
    </div>
  )
}
