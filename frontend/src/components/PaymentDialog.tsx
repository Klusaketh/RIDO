import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useEffect, useState } from 'react'
import { toast } from 'sonner'
import { errorMessage } from '@/api/client'
import { get, post } from '@/api/endpoints'
import type { Rental } from '@/api/types'
import { Button } from './ui/button'
import { Dialog } from './ui/dialog'
import { Field, Input, Select } from './ui/form'
import { inr } from '@/lib/utils'

const due = (r: Rental) => Math.round((r.total_amount + r.late_fee - r.paid_amount) * 100) / 100

export function PaymentDialog({ open, onClose, rental }: { open: boolean; onClose: () => void; rental?: Rental | null }) {
  const qc = useQueryClient()
  const [rentalId, setRentalId] = useState('')
  const [amount, setAmount] = useState('')
  const [method, setMethod] = useState('UPI')
  const [error, setError] = useState('')
  const rentals = useQuery({ queryKey: ['rentals', ''], queryFn: () => get<Rental[]>('/api/rentals'), enabled: open && !rental })
  const options = (rentals.data ?? []).filter((r) => r.status !== 'cancelled' && due(r) > 0).slice(0, 200)
  const current = rental ?? options.find((r) => String(r.rental_id) === rentalId)

  useEffect(() => { if (open) { setError(''); setMethod('UPI'); setRentalId(rental ? String(rental.rental_id) : ''); setAmount(rental ? String(due(rental)) : '') } }, [open, rental])
  useEffect(() => { if (!rental && current) setAmount(String(due(current))) }, [rentalId]) // eslint-disable-line react-hooks/exhaustive-deps

  const m = useMutation({
    mutationFn: () => post<{ outstanding_after: number }>('/api/payments', { rental_id: Number(rentalId || rental?.rental_id), amount: Number(amount), payment_method: method }),
    onSuccess: (r) => { qc.invalidateQueries(); toast.success(`Payment recorded (simulated). Balance: ${inr(r.outstanding_after, 2)}`); onClose() },
    onError: (e) => setError(errorMessage(e)),
  })
  const valid = !!(rentalId || rental) && Number(amount) > 0
  return (
    <Dialog open={open} onClose={onClose} title="Record payment" description="Simulated: no real card, UPI or bank transaction is processed.">
      <div className="space-y-4">
        {rental ? (
          <div className="rounded-lg bg-muted/60 p-3 text-sm"><p className="font-medium">Rental #{rental.rental_id} · {rental.customer_name}</p><p className="text-muted-foreground">{rental.vehicle_brand} {rental.vehicle_model} · balance {inr(due(rental), 2)}</p></div>
        ) : (
          <Field label="Rental"><Select value={rentalId} onChange={(e) => setRentalId(e.target.value)}>
            <option value="">{rentals.isLoading ? 'Loading…' : options.length ? 'Select a rental with a balance' : 'No rentals with a balance'}</option>
            {options.map((r) => <option key={r.rental_id} value={r.rental_id}>#{r.rental_id} · {r.customer_name} · {r.vehicle_model} · due {inr(due(r), 2)}</option>)}</Select></Field>)}
        <div className="grid gap-4 sm:grid-cols-2">
          <Field label="Amount (₹)" hint={current ? `Outstanding ${inr(due(current), 2)}` : undefined}><Input type="number" min="1" step="0.01" value={amount} onChange={(e) => setAmount(e.target.value)} /></Field>
          <Field label="Method"><Select value={method} onChange={(e) => setMethod(e.target.value)}><option>UPI</option><option>Card</option><option>Cash</option></Select></Field>
        </div>
        {error && <p className="rounded-lg bg-danger-soft px-3 py-2 text-sm text-danger" role="alert">{error}</p>}
        <div className="flex justify-end gap-2"><Button variant="outline" onClick={onClose}>Cancel</Button><Button onClick={() => { setError(''); m.mutate() }} disabled={!valid} loading={m.isPending}>Record payment</Button></div>
      </div>
    </Dialog>
  )
}
