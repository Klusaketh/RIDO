import { useMutation } from '@tanstack/react-query'
import { Search } from 'lucide-react'
import { useState } from 'react'
import { toast } from 'sonner'
import { errorMessage } from '@/api/client'
import { post } from '@/api/endpoints'
import type { SearchResponse } from '@/api/types'
import { RentalWizard, type RentalDraft } from '../RentalWizard'
import { Badge } from '../ui/badge'
import { Button } from '../ui/button'
import { Card, CardBody } from '../ui/card'
import { EmptyState } from '../ui/feedback'
import { Input } from '../ui/form'
import { AiModeBadge } from './AiModeBadge'
import { fmtDate, inr } from '@/lib/utils'

const EXAMPLES = ['Show available automatic cars under ₹2,000', 'Find SUVs for tomorrow', 'Show vehicles suitable for five passengers', 'Show cars available for the next weekend']
const LABEL: Record<string, string> = { type: 'Type', vehicle_class: 'Class', transmission: 'Transmission', fuel_type: 'Fuel', min_seats: 'Min seats', max_price: 'Max ₹/day', min_price: 'Min ₹/day', date_from: 'From', date_to: 'To', days: 'Days', text: 'Name' }

export function SearchTab() {
  const [q, setQ] = useState('')
  const [book, setBook] = useState<RentalDraft | null>(null)
  const m = useMutation({ mutationFn: (query: string) => post<SearchResponse>('/api/ai/search', { query }), onError: (e) => toast.error(errorMessage(e)) })
  const run = (t: string) => { const v = t.trim(); if (v.length >= 2) { setQ(v); m.mutate(v) } }
  const r = m.data
  return (
    <div className="space-y-4">
      <Card><CardBody className="space-y-3">
        <form onSubmit={(e) => { e.preventDefault(); run(q) }} className="flex gap-2">
          <div className="relative flex-1"><Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" /><Input className="h-11 pl-9" value={q} onChange={(e) => setQ(e.target.value)} placeholder="Describe what you're looking for…" maxLength={300} aria-label="Natural language search" /></div>
          <Button type="submit" size="lg" loading={m.isPending}>Search</Button>
        </form>
        <div className="flex flex-wrap gap-2">{EXAMPLES.map((s) => <button key={s} onClick={() => run(s)} className="rounded-full border px-3 py-1.5 text-xs text-muted-foreground transition-colors hover:bg-muted hover:text-foreground">{s}</button>)}</div>
      </CardBody></Card>
      {!r ? <Card><EmptyState icon={<Search className="h-5 w-5" />} title="Search in plain English" description="Your sentence is converted into validated filters, then the real database is searched through the backend." /></Card> : (<>
        <Card><CardBody className="space-y-3">
          <div className="flex flex-wrap items-center gap-2"><AiModeBadge mode={r.mode} /><span className="text-sm text-muted-foreground">Understood as these filters (validated by the server):</span></div>
          <div className="flex flex-wrap gap-2">{Object.entries(r.filters).filter(([, v]) => v != null && v !== '').map(([k, v]) => <Badge key={k} tone="primary">{LABEL[k] ?? k}: {String(v)}</Badge>)}
            {Object.values(r.filters).every((v) => v == null || v === '') && <span className="text-sm text-muted-foreground">No specific filters</span>}</div>
          <p className="text-xs text-muted-foreground">Availability checked for {fmtDate(r.resolved_dates.from)}{r.resolved_dates.to !== r.resolved_dates.from && ` → ${fmtDate(r.resolved_dates.to)}`} · {r.count} result(s)</p>
          {r.notes.map((n) => <p key={n} className="rounded-lg bg-muted/60 px-3 py-2 text-xs text-muted-foreground">{n}</p>)}
        </CardBody></Card>
        {r.results.length === 0 ? <Card><EmptyState title="No matching vehicles" description="Try a different budget, vehicle type or date." /></Card> : (
          <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-3">{r.results.map((v) => (
            <Card key={v.vehicle_id} className="animate-in p-4">
              <div className="flex items-start justify-between gap-2"><div><p className="font-semibold">{v.brand} {v.model}</p><p className="text-xs text-muted-foreground">{v.type} · {v.seating_capacity} seats · {v.transmission} · {v.fuel_type}</p></div><Badge tone="success">Available</Badge></div>
              <div className="mt-4 flex items-end justify-between"><div><p className="text-lg font-semibold tabular-nums">{inr(v.rental_rate)}<span className="text-xs font-normal text-muted-foreground">/day</span></p><p className="text-xs text-muted-foreground">≈ {inr(v.estimated_total)} for {r.resolved_dates.days} day(s)</p></div>
                <Button size="sm" variant="soft" onClick={() => setBook({ vehicle_id: v.vehicle_id, date_from: r.resolved_dates.from, date_to: r.resolved_dates.to })}>Book</Button></div>
            </Card>))}</div>)}
      </>)}
      <RentalWizard open={!!book} initial={book ?? undefined} onClose={() => setBook(null)} />
    </div>
  )
}
