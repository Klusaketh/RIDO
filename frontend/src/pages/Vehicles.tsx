import { zodResolver } from '@hookform/resolvers/zod'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Car, Pencil, Plus, Search, Trash2 } from 'lucide-react'
import { useState } from 'react'
import { useForm } from 'react-hook-form'
import { toast } from 'sonner'
import { z } from 'zod'
import { errorMessage } from '@/api/client'
import { del, get, post, put } from '@/api/endpoints'
import { VEHICLE_TYPES, type MaintenanceRecord, type Rental, type Vehicle } from '@/api/types'
import { ConfirmDialog } from '@/components/ConfirmDialog'
import { StatusBadge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Card } from '@/components/ui/card'
import { Dialog } from '@/components/ui/dialog'
import { EmptyState, ErrorState, PageHeader, TableSkeleton } from '@/components/ui/feedback'
import { Field, Input, Select } from '@/components/ui/form'
import { Table, Td, Th, Tr } from '@/components/ui/table'
import { fmtDate, inr } from '@/lib/utils'

const schema = z.object({
  brand: z.string().min(1, 'Required'), model: z.string().min(1, 'Required'),
  plate_number: z.string().min(4, 'Min 4 characters').max(20),
  type: z.enum(VEHICLE_TYPES as [string, ...string[]]),
  rental_rate: z.number({ error: 'Enter a rate' }).positive('Must be above 0'),
  transmission: z.enum(['Manual', 'Automatic']),
  seating_capacity: z.number({ error: 'Enter seats' }).int().min(1).max(60),
  fuel_type: z.string().min(1), last_service_date: z.string().optional(), next_service_due: z.string().optional(),
})
type Form = z.infer<typeof schema>

function VehicleForm({ vehicle, onDone }: { vehicle?: Vehicle; onDone: () => void }) {
  const qc = useQueryClient()
  const { register, handleSubmit, formState: { errors } } = useForm<Form>({
    resolver: zodResolver(schema),
    defaultValues: vehicle ? { ...vehicle, last_service_date: vehicle.last_service_date ?? '', next_service_due: vehicle.next_service_due ?? '' }
      : { type: 'Hatchback', transmission: 'Manual', fuel_type: 'Petrol', seating_capacity: 5 },
  })
  const m = useMutation({
    mutationFn: (v: Form) => {
      const body = { ...v, last_service_date: v.last_service_date || null, next_service_due: v.next_service_due || null }
      return vehicle ? put(`/api/vehicles/${vehicle.vehicle_id}`, body) : post('/api/vehicles', body)
    },
    onSuccess: () => { qc.invalidateQueries(); toast.success(vehicle ? 'Vehicle updated' : 'Vehicle added'); onDone() },
    onError: (e) => toast.error(errorMessage(e)),
  })
  return (
    <form onSubmit={handleSubmit((v) => m.mutate(v))} className="grid gap-4 sm:grid-cols-2" noValidate>
      <Field label="Brand" error={errors.brand?.message}><Input {...register('brand')} placeholder="Hyundai" /></Field>
      <Field label="Model" error={errors.model?.message}><Input {...register('model')} placeholder="Creta" /></Field>
      <Field label="Registration number" error={errors.plate_number?.message}><Input {...register('plate_number')} placeholder="TS09AB1234" className="uppercase" /></Field>
      <Field label="Type"><Select {...register('type')}>{VEHICLE_TYPES.map((t) => <option key={t}>{t}</option>)}</Select></Field>
      <Field label="Rental rate (₹ per day)" error={errors.rental_rate?.message}><Input type="number" step="1" {...register('rental_rate', { valueAsNumber: true })} /></Field>
      <Field label="Seats" error={errors.seating_capacity?.message}><Input type="number" {...register('seating_capacity', { valueAsNumber: true })} /></Field>
      <Field label="Transmission"><Select {...register('transmission')}><option>Manual</option><option>Automatic</option></Select></Field>
      <Field label="Fuel"><Select {...register('fuel_type')}>{['Petrol', 'Diesel', 'Electric', 'Hybrid'].map((f) => <option key={f}>{f}</option>)}</Select></Field>
      <Field label="Last service date"><Input type="date" {...register('last_service_date')} /></Field>
      <Field label="Next service due"><Input type="date" {...register('next_service_due')} /></Field>
      <div className="flex justify-end gap-2 sm:col-span-2"><Button variant="outline" onClick={onDone}>Cancel</Button><Button type="submit" loading={m.isPending}>{vehicle ? 'Save changes' : 'Add vehicle'}</Button></div>
    </form>
  )
}

function VehicleDetail({ id }: { id: number }) {
  const q = useQuery({ queryKey: ['vehicle', id], queryFn: () => get<Vehicle & { maintenance_history: MaintenanceRecord[]; recent_rentals: Rental[] }>(`/api/vehicles/${id}`) })
  if (q.isLoading) return <TableSkeleton rows={4} />
  if (q.isError || !q.data) return <ErrorState message={errorMessage(q.error)} />
  const v = q.data
  return (
    <div className="space-y-5">
      <div className="grid grid-cols-2 gap-3 text-sm sm:grid-cols-4">
        {[['Plate', v.plate_number], ['Rate', inr(v.rental_rate) + '/day'], ['Seats', v.seating_capacity], ['Last service', fmtDate(v.last_service_date)]].map(([k, val]) => (
          <div key={String(k)} className="rounded-lg bg-muted/60 p-3"><p className="text-xs text-muted-foreground">{k}</p><p className="mt-0.5 font-medium">{val}</p></div>))}
      </div>
      <div><h4 className="mb-2 text-sm font-semibold">Maintenance history</h4>
        {v.maintenance_history.length === 0 ? <p className="text-sm text-muted-foreground">No records.</p> : (
          <div className="max-h-48 divide-y overflow-y-auto rounded-lg border">{v.maintenance_history.map((m) => (
            <div key={m.maintenance_id} className="flex items-center justify-between gap-3 px-3 py-2 text-sm"><div className="min-w-0"><p className="truncate">{m.description}</p><p className="text-xs text-muted-foreground">{fmtDate(m.service_date)}</p></div><div className="flex shrink-0 items-center gap-2"><StatusBadge status={m.issue_type} /><span className="tabular-nums">{inr(m.cost)}</span></div></div>))}</div>)}
      </div>
      <div><h4 className="mb-2 text-sm font-semibold">Recent rentals</h4>
        {v.recent_rentals.length === 0 ? <p className="text-sm text-muted-foreground">No rentals yet.</p> : (
          <div className="max-h-48 divide-y overflow-y-auto rounded-lg border">{v.recent_rentals.map((r) => (
            <div key={r.rental_id} className="flex items-center justify-between gap-3 px-3 py-2 text-sm"><span>{r.customer_name} <span className="text-muted-foreground">· {fmtDate(r.rental_date)} → {fmtDate(r.return_date)}</span></span><StatusBadge status={r.status} /></div>))}</div>)}
      </div>
    </div>
  )
}

export default function Vehicles() {
  const qc = useQueryClient()
  const [q, setQ] = useState(''); const [type, setType] = useState(''); const [status, setStatus] = useState('')
  const [editing, setEditing] = useState<Vehicle | 'new' | null>(null)
  const [deleting, setDeleting] = useState<Vehicle | null>(null)
  const [detail, setDetail] = useState<Vehicle | null>(null)
  const list = useQuery({ queryKey: ['vehicles', q, type, status], queryFn: () => get<Vehicle[]>('/api/vehicles', { q: q || undefined, type: type || undefined, status: status || undefined }) })
  const rm = useMutation({
    mutationFn: (id: number) => del(`/api/vehicles/${id}`),
    onSuccess: () => { qc.invalidateQueries(); toast.success('Vehicle deleted'); setDeleting(null) },
    onError: (e) => { toast.error(errorMessage(e)); setDeleting(null) },
  })
  return (
    <div>
      <PageHeader title="Vehicles" description="Manage your fleet, rates and availability." actions={<Button onClick={() => setEditing('new')}><Plus className="h-4 w-4" />Add vehicle</Button>} />
      <Card>
        <div className="flex flex-wrap gap-3 border-b p-4">
          <div className="relative min-w-52 flex-1"><Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" /><Input className="pl-9" placeholder="Search brand, model or plate…" value={q} onChange={(e) => setQ(e.target.value)} aria-label="Search vehicles" /></div>
          <Select className="w-40" value={type} onChange={(e) => setType(e.target.value)} aria-label="Filter by type"><option value="">All types</option>{VEHICLE_TYPES.map((t) => <option key={t}>{t}</option>)}</Select>
          <Select className="w-44" value={status} onChange={(e) => setStatus(e.target.value)} aria-label="Filter by status"><option value="">All statuses</option><option>Available</option><option>Rented</option><option>Under Maintenance</option></Select>
        </div>
        {list.isLoading ? <TableSkeleton /> : list.isError ? <ErrorState message={errorMessage(list.error)} onRetry={() => list.refetch()} />
          : list.data!.length === 0 ? <EmptyState icon={<Car className="h-5 w-5" />} title="No vehicles found" description="Try different filters or add a new vehicle." action={<Button size="sm" onClick={() => setEditing('new')}>Add vehicle</Button>} />
          : (<Table>
            <thead><tr><Th>Vehicle</Th><Th>Type</Th><Th>Specs</Th><Th>Rate / day</Th><Th>Status</Th><Th>Next service</Th><Th className="text-right">Actions</Th></tr></thead>
            <tbody>{list.data!.map((v) => (
              <Tr key={v.vehicle_id}>
                <Td><button className="text-left hover:underline" onClick={() => setDetail(v)}><p className="font-medium">{v.brand} {v.model}</p><p className="text-xs text-muted-foreground">{v.plate_number}</p></button></Td>
                <Td>{v.type}</Td>
                <Td className="text-muted-foreground">{v.seating_capacity} seats · {v.transmission} · {v.fuel_type}</Td>
                <Td className="tabular-nums font-medium">{inr(v.rental_rate)}</Td>
                <Td><StatusBadge status={v.current_status} /></Td>
                <Td className="whitespace-nowrap text-muted-foreground">{fmtDate(v.next_service_due)}</Td>
                <Td className="text-right"><div className="flex justify-end gap-1">
                  <Button variant="ghost" size="icon" aria-label={`Edit ${v.model}`} onClick={() => setEditing(v)}><Pencil className="h-4 w-4" /></Button>
                  <Button variant="ghost" size="icon" aria-label={`Delete ${v.model}`} onClick={() => setDeleting(v)}><Trash2 className="h-4 w-4 text-danger" /></Button></div></Td>
              </Tr>))}</tbody>
          </Table>)}
      </Card>
      <Dialog open={!!editing} onClose={() => setEditing(null)} title={editing === 'new' ? 'Add vehicle' : 'Edit vehicle'} wide>
        {editing && <VehicleForm vehicle={editing === 'new' ? undefined : editing} onDone={() => setEditing(null)} />}
      </Dialog>
      <Dialog open={!!detail} onClose={() => setDetail(null)} title={detail ? `${detail.brand} ${detail.model}` : ''} description="Maintenance and rental history" wide>{detail && <VehicleDetail id={detail.vehicle_id} />}</Dialog>
      <ConfirmDialog open={!!deleting} onClose={() => setDeleting(null)} danger title="Delete vehicle?" confirmLabel="Delete" loading={rm.isPending}
        message={deleting ? `${deleting.brand} ${deleting.model} (${deleting.plate_number}) will be removed. Vehicles with rental history cannot be deleted.` : ''}
        onConfirm={() => deleting && rm.mutate(deleting.vehicle_id)} />
    </div>
  )
}
