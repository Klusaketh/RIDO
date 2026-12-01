import { zodResolver } from '@hookform/resolvers/zod'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { AlertTriangle, CheckCheck, Plus, Trash2, Wrench } from 'lucide-react'
import { useState } from 'react'
import { useForm } from 'react-hook-form'
import { toast } from 'sonner'
import { z } from 'zod'
import { errorMessage } from '@/api/client'
import { del, get, post, put } from '@/api/endpoints'
import type { Dashboard, MaintenanceRecord, Vehicle } from '@/api/types'
import { ConfirmDialog } from '@/components/ConfirmDialog'
import { StatusBadge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Card, CardHeader } from '@/components/ui/card'
import { Dialog } from '@/components/ui/dialog'
import { EmptyState, ErrorState, PageHeader, TableSkeleton } from '@/components/ui/feedback'
import { Field, Input, Select } from '@/components/ui/form'
import { Table, Td, Th, Tr } from '@/components/ui/table'
import { fmtDate, inr, todayIso } from '@/lib/utils'

const schema = z.object({
  vehicle_id: z.number({ error: 'Select a vehicle' }).int().positive('Select a vehicle'), service_date: z.string().min(1, 'Pick a date'),
  description: z.string().min(3, 'Describe the work'), cost: z.number({ error: 'Enter a cost' }).min(0),
  status: z.enum(['scheduled', 'in_progress', 'completed']), issue_type: z.enum(['service', 'repair', 'damage']),
})
type Form = z.infer<typeof schema>

function AddDialog({ open, onClose, vehicleId }: { open: boolean; onClose: () => void; vehicleId?: number }) {
  const qc = useQueryClient()
  const vehicles = useQuery({ queryKey: ['vehicles', '', '', ''], queryFn: () => get<Vehicle[]>('/api/vehicles'), enabled: open })
  const { register, handleSubmit, reset, formState: { errors } } = useForm<Form>({ resolver: zodResolver(schema), defaultValues: { service_date: todayIso(), status: 'completed', issue_type: 'service', cost: 0, vehicle_id: vehicleId } })
  const m = useMutation({
    mutationFn: (v: Form) => post('/api/maintenance', v),
    onSuccess: () => { qc.invalidateQueries(); toast.success('Maintenance record saved'); reset(); onClose() },
    onError: (e) => toast.error(errorMessage(e)),
  })
  return (
    <Dialog open={open} onClose={onClose} title="Record maintenance" description="Scheduled and in-progress work blocks bookings that overlap its date.">
      <form onSubmit={handleSubmit((v) => m.mutate(v))} className="grid gap-4 sm:grid-cols-2" noValidate>
        <Field label="Vehicle" error={errors.vehicle_id?.message} className="sm:col-span-2"><Select {...register('vehicle_id', { valueAsNumber: true })}><option value="">Select vehicle</option>
          {vehicles.data?.map((v) => <option key={v.vehicle_id} value={v.vehicle_id}>{v.brand} {v.model} · {v.plate_number}</option>)}</Select></Field>
        <Field label="Date" error={errors.service_date?.message}><Input type="date" {...register('service_date')} /></Field>
        <Field label="Cost (₹)" error={errors.cost?.message}><Input type="number" min="0" {...register('cost', { valueAsNumber: true })} /></Field>
        <Field label="Type"><Select {...register('issue_type')}><option value="service">Service</option><option value="repair">Repair</option><option value="damage">Damage</option></Select></Field>
        <Field label="Status"><Select {...register('status')}><option value="completed">Completed</option><option value="in_progress">In progress</option><option value="scheduled">Scheduled</option></Select></Field>
        <Field label="Description" error={errors.description?.message} className="sm:col-span-2"><Input {...register('description')} placeholder="e.g. Oil change and brake inspection" /></Field>
        <div className="flex justify-end gap-2 sm:col-span-2"><Button variant="outline" onClick={onClose}>Cancel</Button><Button type="submit" loading={m.isPending}>Save record</Button></div>
      </form>
    </Dialog>
  )
}

export default function Maintenance() {
  const qc = useQueryClient()
  const [status, setStatus] = useState('')
  const [adding, setAdding] = useState(false); const [vid, setVid] = useState<number | undefined>()
  const [deleting, setDeleting] = useState<MaintenanceRecord | null>(null)
  const list = useQuery({ queryKey: ['maintenance', status], queryFn: () => get<MaintenanceRecord[]>('/api/maintenance', { status: status || undefined }) })
  const dash = useQuery({ queryKey: ['dashboard'], queryFn: () => get<Dashboard>('/api/reports/dashboard') })
  const complete = useMutation({
    mutationFn: (id: number) => put(`/api/maintenance/${id}`, { status: 'completed' }),
    onSuccess: () => { qc.invalidateQueries(); toast.success('Marked completed; vehicle availability updated') }, onError: (e) => toast.error(errorMessage(e)),
  })
  const rm = useMutation({
    mutationFn: (id: number) => del(`/api/maintenance/${id}`),
    onSuccess: () => { qc.invalidateQueries(); toast.success('Record deleted'); setDeleting(null) }, onError: (e) => { toast.error(errorMessage(e)); setDeleting(null) },
  })
  const alerts = dash.data?.service_alerts ?? []
  return (
    <div>
      <PageHeader title="Maintenance" description="Servicing, repairs and upcoming service alerts." actions={<Button onClick={() => { setVid(undefined); setAdding(true) }}><Plus className="h-4 w-4" />Record maintenance</Button>} />
      {alerts.length > 0 && (
        <Card className="mb-4 border-warning/40">
          <CardHeader title={<span className="flex items-center gap-2"><AlertTriangle className="h-4 w-4 text-warning" />Vehicles requiring service</span>} description="Overdue or due within 14 days" />
          <div className="grid gap-2 p-4 sm:grid-cols-2 xl:grid-cols-4">{alerts.map((a) => (
            <div key={a.vehicle_id} className="flex items-center justify-between gap-2 rounded-lg border p-3">
              <div className="min-w-0"><p className="truncate text-sm font-medium">{a.brand} {a.model}</p><p className="text-xs text-muted-foreground">{a.days_overdue == null ? 'No service on record' : a.days_overdue > 0 ? `${a.days_overdue} days overdue` : `Due in ${-a.days_overdue} days`}</p></div>
              <Button size="sm" variant="soft" onClick={() => { setVid(a.vehicle_id); setAdding(true) }}>Log</Button></div>))}</div>
        </Card>)}
      <Card>
        <div className="flex gap-3 border-b p-4"><Select className="w-44" value={status} onChange={(e) => setStatus(e.target.value)} aria-label="Filter by status"><option value="">All statuses</option><option value="scheduled">Scheduled</option><option value="in_progress">In progress</option><option value="completed">Completed</option></Select></div>
        {list.isLoading ? <TableSkeleton /> : list.isError ? <ErrorState message={errorMessage(list.error)} onRetry={() => list.refetch()} />
          : list.data!.length === 0 ? <EmptyState icon={<Wrench className="h-5 w-5" />} title="No maintenance records" action={<Button size="sm" onClick={() => setAdding(true)}>Record maintenance</Button>} />
          : (<Table>
            <thead><tr><Th>Date</Th><Th>Vehicle</Th><Th>Description</Th><Th>Type</Th><Th>Status</Th><Th className="text-right">Cost</Th><Th className="text-right">Actions</Th></tr></thead>
            <tbody>{list.data!.slice(0, 200).map((m) => (
              <Tr key={m.maintenance_id}><Td className="whitespace-nowrap">{fmtDate(m.service_date)}</Td><Td>{m.vehicle_model}<p className="text-xs text-muted-foreground">{m.plate_number}</p></Td>
                <Td className="max-w-xs"><span className="line-clamp-2">{m.description}</span></Td><Td><StatusBadge status={m.issue_type} /></Td><Td><StatusBadge status={m.status} /></Td>
                <Td className="text-right tabular-nums">{inr(m.cost)}</Td>
                <Td><div className="flex justify-end gap-1">
                  {m.status !== 'completed' && <Button size="sm" variant="soft" onClick={() => complete.mutate(m.maintenance_id)} loading={complete.isPending && complete.variables === m.maintenance_id}><CheckCheck className="h-3.5 w-3.5" />Complete</Button>}
                  <Button variant="ghost" size="icon" aria-label="Delete record" onClick={() => setDeleting(m)}><Trash2 className="h-4 w-4 text-danger" /></Button></div></Td></Tr>))}</tbody>
          </Table>)}
      </Card>
      <AddDialog open={adding} onClose={() => setAdding(false)} vehicleId={vid} key={vid ?? 'none'} />
      <ConfirmDialog open={!!deleting} onClose={() => setDeleting(null)} danger title="Delete record?" confirmLabel="Delete" loading={rm.isPending} message={deleting ? `${deleting.description} (${fmtDate(deleting.service_date)}) will be permanently removed.` : ''} onConfirm={() => deleting && rm.mutate(deleting.maintenance_id)} />
    </div>
  )
}
