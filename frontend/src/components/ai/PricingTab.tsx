import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { ArrowDownRight, ArrowRight, ArrowUpRight, Info } from 'lucide-react'
import { useState } from 'react'
import { toast } from 'sonner'
import { errorMessage } from '@/api/client'
import { post } from '@/api/endpoints'
import type { PricingItem, PricingResponse } from '@/api/types'
import { ConfirmDialog } from '../ConfirmDialog'
import { Badge } from '../ui/badge'
import { Button } from '../ui/button'
import { Card } from '../ui/card'
import { ErrorState, TableSkeleton } from '../ui/feedback'
import { Select } from '../ui/form'
import { Table, Td, Th, Tr } from '../ui/table'
import { AiModeBadge } from './AiModeBadge'
import { cn, inr } from '@/lib/utils'

export function PricingTab() {
  const qc = useQueryClient()
  const [filter, setFilter] = useState('')
  const [apply, setApply] = useState<PricingItem | null>(null)
  const q = useQuery({ queryKey: ['pricing'], queryFn: () => post<PricingResponse>('/api/ai/pricing', {}), staleTime: 60_000 })
  const m = useMutation({
    mutationFn: (i: PricingItem) => post(`/api/vehicles/${i.vehicle_id}/rate`, { rental_rate: i.suggested_rate }),
    onSuccess: (_d, i) => { toast.success(`${i.vehicle} rate updated to ${inr(i.suggested_rate)}`); setApply(null); qc.invalidateQueries() },
    onError: (e) => { toast.error(errorMessage(e)); setApply(null) },
  })
  if (q.isLoading) return <Card><TableSkeleton rows={8} /></Card>
  if (q.isError || !q.data) return <Card><ErrorState message={errorMessage(q.error)} onRetry={() => q.refetch()} /></Card>
  const d = q.data
  const rows = d.results.filter((r) => !filter || r.action === filter)
  return (
    <div className="space-y-4">
      <Card className="p-4">
        <div className="flex flex-wrap items-center gap-3"><AiModeBadge mode={d.mode} /><span className="text-sm text-muted-foreground">Suggestions are advisory and capped at ±{d.cap_pct}%. A price changes only when you press Apply.</span></div>
        <p className="mt-2 flex items-start gap-1.5 text-xs text-muted-foreground"><Info className="mt-0.5 h-3.5 w-3.5 shrink-0" />{d.method}. {d.data_quality.note} ({d.data_quality.history_days} days of rental history)</p>
      </Card>
      <Card>
        <div className="flex flex-wrap items-center justify-between gap-3 border-b p-4">
          <Select className="w-48" value={filter} onChange={(e) => setFilter(e.target.value)} aria-label="Filter suggestions"><option value="">All suggestions</option><option value="increase">Increase</option><option value="decrease">Decrease</option><option value="hold">Hold</option></Select>
          <Button variant="outline" size="sm" onClick={() => q.refetch()} loading={q.isFetching}>Refresh analysis</Button>
        </div>
        <Table className="min-w-[980px]">
          <thead><tr><Th>Vehicle</Th><Th className="text-right">Current</Th><Th className="text-right">Suggested</Th><Th className="text-right">Change</Th><Th>Confidence</Th><Th>Reasoning</Th><Th /></tr></thead>
          <tbody>{rows.map((r) => (
            <Tr key={r.vehicle_id}>
              <Td><p className="font-medium">{r.vehicle}</p><p className="text-xs text-muted-foreground">{r.type} · 30d util {(r.signals.utilisation_30d * 100).toFixed(0)}%</p></Td>
              <Td className="text-right tabular-nums">{inr(r.current_rate)}</Td>
              <Td className="text-right font-semibold tabular-nums">{inr(r.suggested_rate)}</Td>
              <Td className={cn('text-right tabular-nums font-medium', r.action === 'increase' ? 'text-success' : r.action === 'decrease' ? 'text-danger' : 'text-muted-foreground')}>
                <span className="inline-flex items-center gap-1">{r.action === 'increase' ? <ArrowUpRight className="h-3.5 w-3.5" /> : r.action === 'decrease' ? <ArrowDownRight className="h-3.5 w-3.5" /> : <ArrowRight className="h-3.5 w-3.5" />}{r.pct_change > 0 ? '+' : ''}{r.pct_change}%</span></Td>
              <Td><Badge tone={r.confidence.level === 'high' ? 'success' : r.confidence.level === 'medium' ? 'warning' : 'neutral'} className="capitalize">{r.confidence.level}</Badge><p className="mt-1 max-w-36 text-[11px] text-muted-foreground">{r.confidence.basis}</p></Td>
              <Td className="max-w-md text-xs leading-relaxed text-muted-foreground">{r.reasoning}</Td>
              <Td className="text-right">{r.action !== 'hold' && <Button size="sm" variant="soft" onClick={() => setApply(r)}>Apply</Button>}</Td>
            </Tr>))}</tbody>
        </Table>
      </Card>
      <ConfirmDialog open={!!apply} onClose={() => setApply(null)} title="Apply suggested price?" confirmLabel="Apply new rate" loading={m.isPending}
        message={apply ? `${apply.vehicle}: change the daily rate from ${inr(apply.current_rate)} to ${inr(apply.suggested_rate)} (${apply.pct_change > 0 ? '+' : ''}${apply.pct_change}%). This affects new bookings only.` : ''}
        onConfirm={() => apply && m.mutate(apply)} />
    </div>
  )
}
