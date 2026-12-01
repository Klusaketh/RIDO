import { zodResolver } from '@hookform/resolvers/zod'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Pencil, Plus, Search, Trash2, Users } from 'lucide-react'
import { useState } from 'react'
import { useForm } from 'react-hook-form'
import { toast } from 'sonner'
import { z } from 'zod'
import { errorMessage } from '@/api/client'
import { del, get, post, put } from '@/api/endpoints'
import type { Customer, Rental } from '@/api/types'
import { ConfirmDialog } from '@/components/ConfirmDialog'
import { StatusBadge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Card } from '@/components/ui/card'
import { Dialog } from '@/components/ui/dialog'
import { EmptyState, ErrorState, PageHeader, TableSkeleton } from '@/components/ui/feedback'
import { Field, Input, Textarea } from '@/components/ui/form'
import { Table, Td, Th, Tr } from '@/components/ui/table'
import { fmtDate, inr } from '@/lib/utils'

const schema = z.object({
  name: z.string().min(2, 'Enter full name'), email: z.string().email('Enter a valid email'),
  phone: z.string().min(7, 'Enter a valid phone number').max(20), driver_license: z.string().min(5, 'Min 5 characters').max(30),
  address: z.string().min(3, 'Enter an address'),
})
type Form = z.infer<typeof schema>

function CustomerForm({ customer, onDone }: { customer?: Customer; onDone: () => void }) {
  const qc = useQueryClient()
  const { register, handleSubmit, formState: { errors } } = useForm<Form>({ resolver: zodResolver(schema), defaultValues: customer })
  const m = useMutation({
    mutationFn: (v: Form) => (customer ? put(`/api/customers/${customer.customer_id}`, v) : post('/api/customers', v)),
    onSuccess: () => { qc.invalidateQueries(); toast.success(customer ? 'Customer updated' : 'Customer registered'); onDone() },
    onError: (e) => toast.error(errorMessage(e)),
  })
  return (
    <form onSubmit={handleSubmit((v) => m.mutate(v))} className="grid gap-4 sm:grid-cols-2" noValidate>
      <Field label="Full name" error={errors.name?.message}><Input {...register('name')} /></Field>
      <Field label="Email" error={errors.email?.message}><Input type="email" {...register('email')} /></Field>
      <Field label="Phone" error={errors.phone?.message}><Input {...register('phone')} inputMode="tel" /></Field>
      <Field label="Driver's license" error={errors.driver_license?.message}><Input {...register('driver_license')} /></Field>
      <Field label="Address" error={errors.address?.message} className="sm:col-span-2"><Textarea {...register('address')} /></Field>
      <div className="flex justify-end gap-2 sm:col-span-2"><Button variant="outline" onClick={onDone}>Cancel</Button><Button type="submit" loading={m.isPending}>{customer ? 'Save changes' : 'Register customer'}</Button></div>
    </form>
  )
}

function History({ id }: { id: number }) {
  const q = useQuery({ queryKey: ['customer-rentals', id], queryFn: () => get<Rental[]>(`/api/customers/${id}/rentals`) })
  if (q.isLoading) return <TableSkeleton rows={4} />
  if (q.isError) return <ErrorState message={errorMessage(q.error)} />
  if (!q.data!.length) return <EmptyState title="No rentals yet" description="This customer hasn't rented a vehicle." />
  return (
    <Table>
      <thead><tr><Th>Vehicle</Th><Th>Dates</Th><Th>Amount</Th><Th>Paid</Th><Th>Status</Th></tr></thead>
      <tbody>{q.data!.map((r) => (
        <Tr key={r.rental_id}><Td>{r.vehicle_brand} {r.vehicle_model}</Td><Td className="whitespace-nowrap text-muted-foreground">{fmtDate(r.rental_date)} → {fmtDate(r.return_date)}</Td>
          <Td className="tabular-nums">{inr(r.total_amount + r.late_fee)}</Td><Td className="tabular-nums">{inr(r.paid_amount)}</Td><Td><StatusBadge status={r.status} /></Td></Tr>))}</tbody>
    </Table>
  )
}

export default function Customers() {
  const qc = useQueryClient()
  const [q, setQ] = useState('')
  const [editing, setEditing] = useState<Customer | 'new' | null>(null)
  const [deleting, setDeleting] = useState<Customer | null>(null)
  const [history, setHistory] = useState<Customer | null>(null)
  const list = useQuery({ queryKey: ['customers', q], queryFn: () => get<Customer[]>('/api/customers', { q: q || undefined }) })
  const rm = useMutation({
    mutationFn: (id: number) => del(`/api/customers/${id}`),
    onSuccess: () => { qc.invalidateQueries(); toast.success('Customer deleted'); setDeleting(null) },
    onError: (e) => { toast.error(errorMessage(e)); setDeleting(null) },
  })
  return (
    <div>
      <PageHeader title="Customers" description="Register customers and review their rental history." actions={<Button onClick={() => setEditing('new')}><Plus className="h-4 w-4" />Register customer</Button>} />
      <Card>
        <div className="border-b p-4"><div className="relative max-w-md"><Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" /><Input className="pl-9" placeholder="Search name, email or phone…" value={q} onChange={(e) => setQ(e.target.value)} aria-label="Search customers" /></div></div>
        {list.isLoading ? <TableSkeleton /> : list.isError ? <ErrorState message={errorMessage(list.error)} onRetry={() => list.refetch()} />
          : list.data!.length === 0 ? <EmptyState icon={<Users className="h-5 w-5" />} title="No customers found" description="Register a customer to start creating rentals." action={<Button size="sm" onClick={() => setEditing('new')}>Register customer</Button>} />
          : (<Table>
            <thead><tr><Th>Customer</Th><Th>Contact</Th><Th>License</Th><Th>Rentals</Th><Th>Total billed</Th><Th className="text-right">Actions</Th></tr></thead>
            <tbody>{list.data!.map((c) => (
              <Tr key={c.customer_id}>
                <Td><button className="text-left hover:underline" onClick={() => setHistory(c)}><p className="font-medium">{c.name}</p><p className="max-w-56 truncate text-xs text-muted-foreground">{c.address}</p></button></Td>
                <Td><p>{c.email}</p><p className="text-xs text-muted-foreground">{c.phone}</p></Td>
                <Td className="text-muted-foreground">{c.driver_license}</Td>
                <Td className="tabular-nums">{c.rental_count}</Td><Td className="tabular-nums">{inr(c.total_billed)}</Td>
                <Td className="text-right"><div className="flex justify-end gap-1">
                  <Button variant="ghost" size="icon" aria-label={`Edit ${c.name}`} onClick={() => setEditing(c)}><Pencil className="h-4 w-4" /></Button>
                  <Button variant="ghost" size="icon" aria-label={`Delete ${c.name}`} onClick={() => setDeleting(c)}><Trash2 className="h-4 w-4 text-danger" /></Button></div></Td>
              </Tr>))}</tbody>
          </Table>)}
      </Card>
      <Dialog open={!!editing} onClose={() => setEditing(null)} title={editing === 'new' ? 'Register customer' : 'Edit customer'} wide>{editing && <CustomerForm customer={editing === 'new' ? undefined : editing} onDone={() => setEditing(null)} />}</Dialog>
      <Dialog open={!!history} onClose={() => setHistory(null)} title={history ? `${history.name} — rental history` : ''} wide>{history && <History id={history.customer_id} />}</Dialog>
      <ConfirmDialog open={!!deleting} onClose={() => setDeleting(null)} danger title="Delete customer?" confirmLabel="Delete" loading={rm.isPending}
        message={deleting ? `${deleting.name} will be removed. Customers with rental history cannot be deleted.` : ''} onConfirm={() => deleting && rm.mutate(deleting.customer_id)} />
    </div>
  )
}
