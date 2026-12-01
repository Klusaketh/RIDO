import type { ReactNode } from 'react'
import { cn } from '@/lib/utils'

export interface TabItem { id: string; label: string; icon?: ReactNode }
export function Tabs({ items, value, onChange }: { items: TabItem[]; value: string; onChange: (id: string) => void }) {
  return (
    <div role="tablist" className="flex gap-1 overflow-x-auto rounded-xl border bg-card p-1">
      {items.map((t) => (
        <button key={t.id} role="tab" aria-selected={value === t.id} onClick={() => onChange(t.id)}
          className={cn('flex shrink-0 items-center gap-2 rounded-lg px-3.5 py-2 text-sm font-medium transition-colors',
            value === t.id ? 'bg-primary text-primary-foreground shadow-sm' : 'text-muted-foreground hover:bg-muted hover:text-foreground')}>
          {t.icon}{t.label}
        </button>
      ))}
    </div>
  )
}
