import { useQuery } from '@tanstack/react-query'
import { CreditCard, Plus } from 'lucide-react'
import { useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import { errorMessage } from '@/api/client'
import { get } from '@/api/endpoints'
import type { Payment } from '@/api/types'
import { PaymentDialog } from '@/components/PaymentDialog'
import { Badge, StatusBadge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Card } from '@/components/ui/card'
import { EmptyState, ErrorState, PageHeader, StatCard, TableSkeleton } from '@/components/ui/feedback'
import { Select } from '@/components/ui/form'
import { Table, Td, Th, Tr } from '@/components/ui/table'
import { fmtDate, inr } from '@/lib/utils'

export default function Payments() {
  const [open, setOpen] = useState(false)
  const [method, setMethod] = useState('')
  const list = useQuery({ queryKey: ['payments'], queryFn: () => get<Payment[]>('/api/payments') })
  const rows = useMemo(() => (list.data ?? []).filter((p) => !method || p.payment_method === method), [list.data, method])
  const totals = useMemo(() => {
    const t = { all: 0, UPI: 0, Card: 0, Cash: 0 } as Record<string, number>
    for (const p of list.data ?? []) if (p.payment_status === 'paid') { t.all += p.amount; t[p.payment_method] += p.amount }
    return t
  }, [list.data])
  return (
    <div>
      <PageHeader title="Payments" description="Payment records linked to rentals. Payments are simulated for this demo." actions={<><Badge tone="warning">Simulated payments</Badge><Button onClick={() => setOpen(true)}><Plus className="h-4 w-4" />Record payment</Button></>} />
      <div className="mb-4 grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard label="Collected (latest 500)" value={inr(totals.all)} icon={<CreditCard className="h-4 w-4" />} tone="success" />
        <StatCard label="UPI" value={inr(totals.UPI)} icon={<CreditCard className="h-4 w-4" />} />
        <StatCard label="Card" value={inr(totals.Card)} icon={<CreditCard className="h-4 w-4" />} tone="info" />
        <StatCard label="Cash" value={inr(totals.Cash)} icon={<CreditCard className="h-4 w-4" />} tone="warning" />
      </div>
      <Card>
        <div className="flex gap-3 border-b p-4"><Select className="w-44" value={method} onChange={(e) => setMethod(e.target.value)} aria-label="Filter by method"><option value="">All methods</option><option>UPI</option><option>Card</option><option>Cash</option></Select></div>
        {list.isLoading ? <TableSkeleton /> : list.isError ? <ErrorState message={errorMessage(list.error)} onRetry={() => list.refetch()} />
          : rows.length === 0 ? <EmptyState icon={<CreditCard className="h-5 w-5" />} title="No payments" description="Recorded payments will appear here." action={<Button size="sm" onClick={() => setOpen(true)}>Record payment</Button>} />
          : (<Table>
            <thead><tr><Th>Date</Th><Th>Rental</Th><Th>Customer</Th><Th>Method</Th><Th>Reference</Th><Th>Status</Th><Th className="text-right">Amount</Th></tr></thead>
            <tbody>{rows.map((p) => (
              <Tr key={p.payment_id}><Td className="whitespace-nowrap">{fmtDate(p.payment_date)}</Td>
                <Td><Link className="text-primary hover:underline" to={`/rentals/${p.rental_id}/invoice`}>#{p.rental_id}</Link> <span className="text-muted-foreground">{p.vehicle_model}</span></Td>
                <Td>{p.customer_name}</Td><Td>{p.payment_method}</Td><Td className="text-xs text-muted-foreground">{p.transaction_ref}</Td><Td><StatusBadge status={p.payment_status} /></Td>
                <Td className="text-right font-medium tabular-nums">{inr(p.amount, 2)}</Td></Tr>))}</tbody>
          </Table>)}
      </Card>
      <PaymentDialog open={open} onClose={() => setOpen(false)} />
    </div>
  )
}
