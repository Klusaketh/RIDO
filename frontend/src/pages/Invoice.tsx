import { useQuery } from '@tanstack/react-query'
import { ArrowLeft, Printer } from 'lucide-react'
import { Link, useParams } from 'react-router-dom'
import { errorMessage } from '@/api/client'
import { get } from '@/api/endpoints'
import type { Invoice as InvoiceT } from '@/api/types'
import { StatusBadge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { ErrorState, TableSkeleton } from '@/components/ui/feedback'
import { fmtDate, inr } from '@/lib/utils'

export default function Invoice() {
  const { id } = useParams()
  const q = useQuery({ queryKey: ['invoice', id], queryFn: () => get<InvoiceT>(`/api/rentals/${id}/invoice`) })
  if (q.isLoading) return <TableSkeleton rows={8} />
  if (q.isError || !q.data) return <ErrorState message={errorMessage(q.error)} onRetry={() => q.refetch()} />
  const i = q.data
  return (
    <div className="mx-auto max-w-3xl">
      <div className="no-print mb-4 flex items-center justify-between"><Link to="/rentals" className="flex items-center gap-1.5 text-sm text-muted-foreground hover:text-foreground"><ArrowLeft className="h-4 w-4" />Back to rentals</Link>
        <Button onClick={() => window.print()}><Printer className="h-4 w-4" />Print / Save as PDF</Button></div>
      <div className="rounded-xl border bg-card p-8 shadow-sm print:border-0 print:shadow-none">
        <div className="flex flex-wrap items-start justify-between gap-4 border-b pb-6">
          <div><h1 className="text-2xl font-semibold tracking-tight">Invoice</h1><p className="mt-1 text-sm text-muted-foreground">{i.invoice_number} · issued {fmtDate(i.issued_on)}</p></div>
          <div className="text-right text-sm"><p className="font-semibold">FleetPilot Rentals</p><StatusBadge status={i.rental.status} /></div>
        </div>
        <div className="grid gap-6 py-6 sm:grid-cols-2 text-sm">
          <div><p className="text-xs font-medium uppercase text-muted-foreground">Billed to</p><p className="mt-1 font-medium">{i.customer.name}</p><p className="text-muted-foreground">{i.customer.email}<br />{i.customer.phone}<br />{i.customer.address}</p></div>
          <div><p className="text-xs font-medium uppercase text-muted-foreground">Rental</p><p className="mt-1 font-medium">#{i.rental.rental_id} · {i.vehicle.brand} {i.vehicle.model}</p><p className="text-muted-foreground">{i.vehicle.plate_number}<br />{fmtDate(i.rental.rental_date)} → {fmtDate(i.rental.return_date)}</p></div>
        </div>
        <table className="w-full text-sm"><thead><tr className="border-b text-left text-xs uppercase text-muted-foreground"><th className="py-2">Description</th><th className="py-2 text-right">Qty</th><th className="py-2 text-right">Rate</th><th className="py-2 text-right">Amount</th></tr></thead>
          <tbody>{i.items.map((it) => <tr key={it.description} className="border-b"><td className="py-3 pr-4">{it.description}</td><td className="py-3 text-right tabular-nums">{it.quantity}</td><td className="py-3 text-right tabular-nums">{inr(it.unit_price, 2)}</td><td className="py-3 text-right tabular-nums">{inr(it.amount, 2)}</td></tr>)}</tbody></table>
        <div className="ml-auto mt-4 w-full max-w-xs space-y-1.5 text-sm">
          <div className="flex justify-between"><span className="text-muted-foreground">Total</span><span className="tabular-nums">{inr(i.total, 2)}</span></div>
          <div className="flex justify-between"><span className="text-muted-foreground">Paid</span><span className="tabular-nums">{inr(i.paid, 2)}</span></div>
          <div className="flex justify-between border-t pt-2 text-base font-semibold"><span>Balance due</span><span className="tabular-nums">{inr(i.balance, 2)}</span></div>
        </div>
        {i.payments.length > 0 && <div className="mt-8"><p className="mb-2 text-xs font-medium uppercase text-muted-foreground">Payments</p>
          {i.payments.map((p) => <div key={p.payment_id} className="flex justify-between border-b py-2 text-sm"><span>{fmtDate(p.payment_date)} · {p.payment_method} · <span className="text-muted-foreground">{p.transaction_ref}</span></span><span className="tabular-nums">{inr(p.amount, 2)}</span></div>)}</div>}
        <p className="mt-8 rounded-lg bg-muted/60 p-3 text-xs text-muted-foreground">{i.note}</p>
      </div>
    </div>
  )
}
