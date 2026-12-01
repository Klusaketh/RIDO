import type { ReactNode } from 'react'
import { cn } from '@/lib/utils'

const tones = {
  neutral: 'bg-muted text-muted-foreground',
  primary: 'bg-primary-soft text-primary',
  success: 'bg-success-soft text-success',
  warning: 'bg-warning-soft text-warning',
  danger: 'bg-danger-soft text-danger',
  info: 'bg-info-soft text-info',
}
export type Tone = keyof typeof tones

export function Badge({ tone = 'neutral', children, className }: { tone?: Tone; children: ReactNode; className?: string }) {
  return <span className={cn('inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-xs font-medium', tones[tone], className)}>{children}</span>
}

const statusTone: Record<string, Tone> = {
  Available: 'success', Rented: 'info', 'Under Maintenance': 'warning',
  reserved: 'primary', ongoing: 'info', completed: 'success', cancelled: 'neutral',
  scheduled: 'primary', in_progress: 'warning', paid: 'success', pending: 'warning', refunded: 'neutral',
  low: 'success', medium: 'warning', high: 'danger',
  service: 'info', repair: 'warning', damage: 'danger',
}
export function StatusBadge({ status }: { status: string }) {
  return <Badge tone={statusTone[status] ?? 'neutral'}>{status.replace('_', ' ')}</Badge>
}
