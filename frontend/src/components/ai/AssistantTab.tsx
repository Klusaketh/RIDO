import { useMutation } from '@tanstack/react-query'
import { Bot, CalendarCheck, Send, User } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import { toast } from 'sonner'
import { errorMessage } from '@/api/client'
import { post } from '@/api/endpoints'
import type { ChatReply } from '@/api/types'
import { RentalWizard, type RentalDraft } from '../RentalWizard'
import { Badge } from '../ui/badge'
import { Button } from '../ui/button'
import { Card } from '../ui/card'
import { Input } from '../ui/form'
import { inr, fmtDate } from '@/lib/utils'
import { AiModeBadge } from './AiModeBadge'

interface Msg { role: 'user' | 'assistant'; content: string; meta?: ChatReply }
const SUGGESTIONS = ['I need an SUV for five people for three days under ₹3,000 per day.', 'Cheap automatic hatchback for a weekend trip', 'Bike for two riders tomorrow']

export function AssistantTab() {
  const [msgs, setMsgs] = useState<Msg[]>([{ role: 'assistant', content: 'Hi! Tell me what you need — passengers, budget, vehicle type and dates — and I will find available vehicles from our live fleet.' }])
  const [text, setText] = useState('')
  const [book, setBook] = useState<RentalDraft | null>(null)
  const end = useRef<HTMLDivElement>(null)
  useEffect(() => { end.current?.scrollIntoView({ behavior: 'smooth', block: 'end' }) }, [msgs])

  const send = useMutation({
    mutationFn: (history: Msg[]) => post<ChatReply>('/api/ai/chat', { messages: history.filter((m, i) => !(i === 0 && m.role === 'assistant')).map(({ role, content }) => ({ role, content })) }),
    onSuccess: (r) => setMsgs((m) => [...m, { role: 'assistant', content: r.reply, meta: r }]),
    onError: (e) => toast.error(errorMessage(e)),
  })
  const submit = (t: string) => {
    const v = t.trim(); if (!v || send.isPending) return
    const next = [...msgs, { role: 'user' as const, content: v }]
    setMsgs(next); setText(''); send.mutate(next)
  }

  return (
    <Card className="flex h-[640px] flex-col overflow-hidden">
      <div className="flex-1 space-y-5 overflow-y-auto p-5" aria-live="polite">
        {msgs.map((m, i) => (
          <div key={i} className={`flex gap-3 ${m.role === 'user' ? 'flex-row-reverse' : ''}`}>
            <div className={`flex h-8 w-8 shrink-0 items-center justify-center rounded-full ${m.role === 'user' ? 'bg-primary text-primary-foreground' : 'bg-primary-soft text-primary'}`}>{m.role === 'user' ? <User className="h-4 w-4" /> : <Bot className="h-4 w-4" />}</div>
            <div className={`max-w-[85%] space-y-3 ${m.role === 'user' ? 'items-end' : ''}`}>
              <div className={`whitespace-pre-line rounded-2xl px-4 py-2.5 text-sm leading-relaxed ${m.role === 'user' ? 'bg-primary text-primary-foreground' : 'bg-muted'}`}>{m.content}</div>
              {m.meta && (<>
                {m.meta.vehicles.length > 0 && (
                  <div className="grid gap-2 sm:grid-cols-3">{m.meta.vehicles.slice(0, 3).map((v) => (
                    <div key={v.vehicle_id} className="rounded-xl border bg-card p-3 text-xs"><p className="text-sm font-semibold">{v.name}</p><p className="mt-0.5 text-muted-foreground">{v.type} · {v.seats} seats · {v.transmission}</p>
                      <p className="mt-2 font-medium tabular-nums">{inr(v.rate_per_day)}/day</p>{v.match_score != null && <Badge tone="primary" className="mt-1.5">Match {v.match_score.toFixed(0)}/100</Badge>}</div>))}</div>)}
                {m.meta.booking_draft && (
                  <div className="rounded-xl border border-primary/30 bg-primary-soft p-4 text-sm">
                    <p className="flex items-center gap-2 font-semibold"><CalendarCheck className="h-4 w-4 text-primary" />Booking draft</p>
                    <p className="mt-1">{m.meta.booking_draft.vehicle} · {fmtDate(m.meta.booking_draft.date_from)} → {fmtDate(m.meta.booking_draft.date_to)} · {m.meta.booking_draft.days} day(s) · <span className="font-semibold">{inr(m.meta.booking_draft.estimated_total)}</span></p>
                    <p className="mt-1 text-xs text-muted-foreground">Not booked yet. Choose a customer and confirm.</p>
                    <Button size="sm" className="mt-3" onClick={() => setBook({ vehicle_id: m.meta!.booking_draft!.vehicle_id, date_from: m.meta!.booking_draft!.date_from, date_to: m.meta!.booking_draft!.date_to })}>Book this vehicle</Button>
                  </div>)}
                <div className="flex items-center gap-2"><AiModeBadge mode={m.meta.mode} />{m.meta.notice && <span className="text-xs text-muted-foreground">{m.meta.notice}</span>}</div>
              </>)}
            </div>
          </div>))}
        {send.isPending && <div className="flex items-center gap-3 text-sm text-muted-foreground"><div className="flex h-8 w-8 items-center justify-center rounded-full bg-primary-soft text-primary"><Bot className="h-4 w-4" /></div><span className="animate-pulse">Searching the fleet…</span></div>}
        <div ref={end} />
      </div>
      <div className="border-t p-4">
        {msgs.length <= 1 && <div className="mb-3 flex flex-wrap gap-2">{SUGGESTIONS.map((s) => <button key={s} onClick={() => submit(s)} className="rounded-full border px-3 py-1.5 text-xs text-muted-foreground transition-colors hover:bg-muted hover:text-foreground">{s}</button>)}</div>}
        <form onSubmit={(e) => { e.preventDefault(); submit(text) }} className="flex gap-2">
          <Input value={text} onChange={(e) => setText(e.target.value)} placeholder="Describe the vehicle you need…" maxLength={900} aria-label="Message the rental assistant" />
          <Button type="submit" disabled={!text.trim()} loading={send.isPending}><Send className="h-4 w-4" /><span className="hidden sm:inline">Send</span></Button>
        </form>
      </div>
      <RentalWizard open={!!book} initial={book ?? undefined} onClose={() => setBook(null)} />
    </Card>
  )
}
