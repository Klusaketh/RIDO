import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { CalendarDays, CheckCircle2, Car, Info } from 'lucide-react'
import { useEffect, useState } from 'react'
import { toast } from 'sonner'
import { errorMessage } from '@/api/client'
import { get, post } from '@/api/endpoints'
import type { Customer, Rental, Vehicle } from '@/api/types'
import { Button } from './ui/button'
import { Dialog } from './ui/dialog'
import { Field, Input, Select } from './ui/form'
import { cn, addDays, inr, todayIso } from '@/lib/utils'

export interface RentalDraft { vehicle_id?: number; date_from?: string; date_to?: string; customer_id?: number }

export function RentalWizard({ open, onClose, initial }: { open: boolean; onClose: () => void; initial?: RentalDraft }) {
  const qc = useQueryClient()
  const [customerId, setCustomerId] = useState('')
  const [filter, setFilter] = useState('')
  const [from, setFrom] = useState(todayIso())
  const [to, setTo] = useState(addDays(todayIso(), 2))
  const [vehicleId, setVehicleId] = useState<number | null>(null)
  const [error, setError] = useState('')

  useEffect(() => {
    if (!open) return
    setError(''); setFilter('')
    setCustomerId(initial?.customer_id ? String(initial.customer_id) : '')
    setFrom(initial?.date_from ?? todayIso()); setTo(initial?.date_to ?? addDays(initial?.date_from ?? todayIso(), 2))
    setVehicleId(initial?.vehicle_id ?? null)
  }, [open, initial])

  const customers = useQuery({ queryKey: ['customers', ''], queryFn: () => get<Customer[]>('/api/customers'), enabled: open })
  const datesOk = !!from && !!to && to >= from && from >= todayIso()
  const vehicles = useQuery({ queryKey: ['vehicles-free', from, to], queryFn: () => get<Vehicle[]>('/api/vehicles', { from, to }), enabled: open && datesOk })
  const quote = useQuery({
    queryKey: ['quote', vehicleId, from, to],
    queryFn: () => get<{ days: number; rate: number; total_amount: number; available: boolean; reason: string | null; vehicle: string }>('/api/rentals/quote', { vehicle_id: vehicleId, from, to }),
    enabled: open && datesOk && vehicleId != null,
  })
  const create = useMutation({
    mutationFn: () => post<Rental>('/api/rentals', { customer_id: Number(customerId), vehicle_id: vehicleId, rental_date: from, return_date: to }),
    onSuccess: (r) => { qc.invalidateQueries(); toast.success(`Rental #${r.rental_id} confirmed: ${r.vehicle_brand} ${r.vehicle_model}, ${inr(r.total_amount)}`); onClose() },
    onError: (e) => { const m = errorMessage(e); setError(m); toast.error(m); qc.invalidateQueries({ queryKey: ['vehicles-free'] }) },
  })

  const list = (customers.data ?? []).filter((c) => !filter || `${c.name} ${c.email} ${c.phone}`.toLowerCase().includes(filter.toLowerCase())).slice(0, 80)
  const selectedVisible = vehicles.data?.some((v) => v.vehicle_id === vehicleId)
  if (!open) return null   // all hooks have run; nothing to render while closed
  const canSubmit = !!customerId && datesOk && vehicleId != null && quote.data?.available === true

  return (
    <Dialog open={open} onClose={onClose} title="New rental" description="Only vehicles free for the whole period (bookings and maintenance) are offered." wide>
      <div className="space-y-5">
        <section className="grid gap-3 sm:grid-cols-2">
          <Field label="1 · Customer" className="sm:col-span-2">
            <div className="grid gap-2 sm:grid-cols-[1fr_2fr]">
              <Input placeholder="Filter customers…" value={filter} onChange={(e) => setFilter(e.target.value)} aria-label="Filter customers" />
              <Select value={customerId} onChange={(e) => setCustomerId(e.target.value)} aria-label="Customer">
                <option value="">{customers.isLoading ? 'Loading…' : 'Select a customer'}</option>
                {list.map((c) => <option key={c.customer_id} value={c.customer_id}>{c.name} · {c.phone}</option>)}
              </Select>
            </div>
          </Field>
          <Field label="2 · Rental date" error={from < todayIso() ? 'Cannot be in the past' : undefined}><Input type="date" min={todayIso()} value={from} onChange={(e) => { setFrom(e.target.value); if (to < e.target.value) setTo(e.target.value) }} /></Field>
          <Field label="Return date" error={to < from ? 'Must be on or after the rental date' : undefined}><Input type="date" min={from} value={to} onChange={(e) => setTo(e.target.value)} /></Field>
        </section>

        <section>
          <p className="mb-2 text-xs font-medium text-muted-foreground">3 · Available vehicles {vehicles.data && `(${vehicles.data.length})`}</p>
          {!datesOk ? <p className="rounded-lg bg-muted/60 p-4 text-sm text-muted-foreground">Choose valid dates to see available vehicles.</p>
            : vehicles.isLoading ? <p className="p-4 text-sm text-muted-foreground">Checking availability…</p>
            : vehicles.isError ? <p className="p-4 text-sm text-danger">{errorMessage(vehicles.error)}</p>
            : (vehicles.data?.length ?? 0) === 0 ? <p className="rounded-lg bg-warning-soft p-4 text-sm text-warning">No vehicles are available for these dates. Try different dates.</p>
            : (<div className="grid max-h-64 gap-2 overflow-y-auto pr-1 sm:grid-cols-2">
              {(vehicles.data ?? []).map((v) => (
                <button key={v.vehicle_id} onClick={() => setVehicleId(v.vehicle_id)} aria-pressed={vehicleId === v.vehicle_id}
                  className={cn('flex items-center gap-3 rounded-lg border p-3 text-left transition-colors hover:bg-muted/50', vehicleId === v.vehicle_id && 'border-primary bg-primary-soft')}>
                  <Car className="h-5 w-5 shrink-0 text-muted-foreground" />
                  <span className="min-w-0 flex-1"><span className="block truncate text-sm font-medium">{v.brand} {v.model}</span><span className="block text-xs text-muted-foreground">{v.type} · {v.seating_capacity} seats · {v.transmission}</span></span>
                  <span className="text-sm font-semibold tabular-nums">{inr(v.rental_rate)}</span>
                </button>))}
            </div>)}
          {vehicleId != null && vehicles.data && !selectedVisible && <p className="mt-2 text-xs text-warning">The pre-selected vehicle is not free for these dates.</p>}
        </section>

        <section className="rounded-xl border bg-muted/40 p-4">
          <p className="mb-2 flex items-center gap-2 text-xs font-medium text-muted-foreground"><CalendarDays className="h-3.5 w-3.5" />4 · Summary (calculated by the server)</p>
          {!quote.data ? <p className="text-sm text-muted-foreground">Select a customer, dates and a vehicle.</p> : (
            <div className="space-y-1 text-sm">
              <div className="flex justify-between"><span>{quote.data.vehicle}</span><span className="tabular-nums">{inr(quote.data.rate)} × {quote.data.days} day(s)</span></div>
              <div className="flex justify-between border-t pt-2 text-base font-semibold"><span>Total</span><span className="tabular-nums">{inr(quote.data.total_amount)}</span></div>
              {!quote.data.available && <p className="flex items-center gap-1.5 pt-1 text-sm text-danger"><Info className="h-4 w-4" />{quote.data.reason}</p>}
            </div>)}
        </section>
        {error && <p className="rounded-lg bg-danger-soft px-3 py-2 text-sm text-danger" role="alert">{error}</p>}
        <div className="flex justify-end gap-2"><Button variant="outline" onClick={onClose}>Cancel</Button>
          <Button onClick={() => { setError(''); create.mutate() }} disabled={!canSubmit} loading={create.isPending}><CheckCircle2 className="h-4 w-4" />Confirm booking</Button></div>
      </div>
    </Dialog>
  )
}
