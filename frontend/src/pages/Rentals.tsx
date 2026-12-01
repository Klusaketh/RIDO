import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Ban, CornerDownLeft, FileText, Plus, ReceiptText, Wallet } from 'lucide-react'
import { useState } from 'react'
import { Link } from 'react-router-dom'
import { toast } from 'sonner'
import { errorMessage } from '@/api/client'
import { get, post } from '@/api/endpoints'
import type { Rental } from '@/api/types'
import { ConfirmDialog } from '@/components/ConfirmDialog'
import { PaymentDialog } from '@/components/PaymentDialog'
import { RentalWizard } from '@/components/RentalWizard'
import { StatusBadge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Card } from '@/components/ui/card'
import { Dialog } from '@/components/ui/dialog'
import { EmptyState, ErrorState, PageHeader, TableSkeleton } from '@/components/ui/feedback'
import { Field, Input, Textarea } from '@/components/ui/form'
import { Table, Td, Th, Tr } from '@/components/ui/table'
import { cn, fmtDate, inr, todayIso } from '@/lib/utils'

function ReturnDialog({ rental, onClose }: { rental: Rental | null; onClose: () => void }) {
  const qc = useQueryClient()
  const [date, setDate] = useState(todayIso()); const [damage, setDamage] = useState(false); const [notes, setNotes] = useState('')
  const m = useMutation({
    mutationFn: () => post<Rental>(`/api/rentals/${rental!.rental_id}/return`, { actual_return_date: date, damage_reported: damage, damage_notes: damage ? notes || 'Inspection required' : null }),
    onSuccess: (r) => { qc.invalidateQueries(); toast.success(r.late_fee > 0 ? `Vehicle returned. Late fee ${inr(r.late_fee)} applied.` : 'Vehicle returned and marked available'); onClose() },
    onError: (e) => toast.error(errorMessage(e)),
  })
  return (
    <Dialog open={!!rental} onClose={onClose} title="Return vehicle" description={rental ? `${rental.vehicle_brand} ${rental.vehicle_model} · due back ${fmtDate(rental.return_date)}` : ''}>
      <div className="space-y-4">
        <Field label="Actual return date" hint="Returning after the due date adds a late fee of one day's rate per extra day."><Input type="date" value={date} min={rental?.rental_date} onChange={(e) => setDate(e.target.value)} /></Field>
        <label className="flex items-center gap-2 text-sm"><input type="checkbox" checked={damage} onChange={(e) => setDamage(e.target.checked)} className="h-4 w-4 accent-[var(--primary)]" />Report damage (creates a maintenance record)</label>
        {damage && <Field label="Damage notes"><Textarea value={notes} onChange={(e) => setNotes(e.target.value)} maxLength={500} /></Field>}
        <div className="flex justify-end gap-2"><Button variant="outline" onClick={onClose}>Cancel</Button><Button onClick={() => m.mutate()} loading={m.isPending}><CornerDownLeft className="h-4 w-4" />Complete return</Button></div>
      </div>
    </Dialog>
  )
}

export default function Rentals() {
  const qc = useQueryClient()
  const [status, setStatus] = useState('')
  const [wizard, setWizard] = useState(false)
  const [paying, setPaying] = useState<Rental | null>(null)
  const [returning, setReturning] = useState<Rental | null>(null)
  const [cancelling, setCancelling] = useState<Rental | null>(null)
  const list = useQuery({ queryKey: ['rentals', status], queryFn: () => get<Rental[]>('/api/rentals', { status: status || undefined }) })
  const cancel = useMutation({
    mutationFn: (id: number) => post(`/api/rentals/${id}/cancel`),
    onSuccess: () => { qc.invalidateQueries(); toast.success('Rental cancelled; the dates are free again'); setCancelling(null) },
    onError: (e) => { toast.error(errorMessage(e)); setCancelling(null) },
  })
  const tabs = [['', 'All'], ['reserved', 'Reserved'], ['ongoing', 'Ongoing'], ['completed', 'Completed'], ['cancelled', 'Cancelled']]
  return (
    <div>
      <PageHeader title="Rentals" description="Create bookings, process returns and track status." actions={<Button onClick={() => setWizard(true)}><Plus className="h-4 w-4" />New rental</Button>} />
      <Card>
        <div className="flex gap-1 overflow-x-auto border-b p-3">
          {tabs.map(([v, l]) => <button key={v} onClick={() => setStatus(v)} className={cn('rounded-lg px-3 py-1.5 text-sm font-medium transition-colors', status === v ? 'bg-primary-soft text-primary' : 'text-muted-foreground hover:bg-muted')}>{l}</button>)}
        </div>
        {list.isLoading ? <TableSkeleton /> : list.isError ? <ErrorState message={errorMessage(list.error)} onRetry={() => list.refetch()} />
          : list.data!.length === 0 ? <EmptyState icon={<FileText className="h-5 w-5" />} title="No rentals here" description="Create a rental to get started." action={<Button size="sm" onClick={() => setWizard(true)}>New rental</Button>} />
          : (<Table className="min-w-[960px]">
            <thead><tr><Th>#</Th><Th>Customer</Th><Th>Vehicle</Th><Th>Dates</Th><Th>Total</Th><Th>Balance</Th><Th>Status</Th><Th className="text-right">Actions</Th></tr></thead>
            <tbody>{list.data!.map((r) => {
              const total = r.total_amount + r.late_fee; const balance = Math.round((total - r.paid_amount) * 100) / 100
              return (
                <Tr key={r.rental_id}>
                  <Td className="text-muted-foreground">{r.rental_id}</Td><Td className="font-medium">{r.customer_name}</Td>
                  <Td>{r.vehicle_brand} {r.vehicle_model}<p className="text-xs text-muted-foreground">{r.plate_number}</p></Td>
                  <Td className="whitespace-nowrap text-muted-foreground">{fmtDate(r.rental_date)} → {fmtDate(r.return_date)}<p className="text-xs">{r.days} day(s){r.actual_return_date && r.actual_return_date !== r.return_date ? ` · returned ${fmtDate(r.actual_return_date)}` : ''}</p></Td>
                  <Td className="tabular-nums">{inr(total)}{r.late_fee > 0 && <p className="text-xs text-warning">incl. {inr(r.late_fee)} late fee</p>}</Td>
                  <Td className={cn('tabular-nums', r.status !== 'cancelled' && balance > 0 ? 'font-medium text-warning' : 'text-muted-foreground')}>{r.status === 'cancelled' ? '—' : balance > 0 ? inr(balance) : 'Paid'}</Td>
                  <Td><StatusBadge status={r.status} />{r.damage_reported && <p className="mt-1 text-xs text-danger">Damage reported</p>}</Td>
                  <Td><div className="flex justify-end gap-1">
                    {r.status !== 'cancelled' && balance > 0 && <Button variant="soft" size="sm" onClick={() => setPaying(r)}><Wallet className="h-3.5 w-3.5" />Pay</Button>}
                    {r.status === 'ongoing' && <Button variant="outline" size="sm" onClick={() => setReturning(r)}><CornerDownLeft className="h-3.5 w-3.5" />Return</Button>}
                    {(r.status === 'reserved' || r.status === 'ongoing') && <Button variant="ghost" size="icon" aria-label="Cancel rental" onClick={() => setCancelling(r)}><Ban className="h-4 w-4 text-danger" /></Button>}
                    <Link to={`/rentals/${r.rental_id}/invoice`} aria-label="Invoice"><Button variant="ghost" size="icon" tabIndex={-1}><ReceiptText className="h-4 w-4" /></Button></Link>
                  </div></Td>
                </Tr>)
            })}</tbody>
          </Table>)}
      </Card>
      <RentalWizard open={wizard} onClose={() => setWizard(false)} />
      <PaymentDialog open={!!paying} rental={paying} onClose={() => setPaying(null)} />
      {returning && <ReturnDialog rental={returning} onClose={() => setReturning(null)} />}
      <ConfirmDialog open={!!cancelling} onClose={() => setCancelling(null)} danger title="Cancel this rental?" confirmLabel="Cancel rental" loading={cancel.isPending}
        message={cancelling ? `Rental #${cancelling.rental_id} for ${cancelling.customer_name} will be cancelled and the vehicle's dates released.` : ''} onConfirm={() => cancelling && cancel.mutate(cancelling.rental_id)} />
    </div>
  )
}
