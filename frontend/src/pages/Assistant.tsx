import { motion } from "framer-motion";
import { Bot, Check, RotateCcw, SendHorizontal, X } from "lucide-react";
import { FormEvent, ReactNode, useEffect, useRef, useState } from "react";
import { api, errorMessage } from "../api";
import { useApp } from "../App";
import { BookingDrawer, type BookingPrefill } from "../components/booking";
import { EASE, ModeBadge, PageHeader, Presence, Route, useAsync, useToast } from "../components/ui";
import { VehiclePhoto } from "../components/vehicles";
import { money } from "../format";
import type { BookingDraft, ChatMessage, ChatResponse, Customer, VehicleCard } from "../types";

type Turn = ChatMessage & { meta?: Omit<ChatResponse, "reply"> };

const SUGGESTIONS = [
  "SUV for 5 people for 3 days from tomorrow, under ₹4,000 a day",
  "Cheapest automatic car this weekend",
  "A scooter for 2 days starting today",
  "7-seater for a family trip next weekend",
];

/** Staff use it for any customer; in the customer portal it only ever books for the signed-in customer. */
export default function Assistant({ portal = false }: { portal?: boolean }) {
  const { health } = useApp();
  const [turns, setTurns] = useState<Turn[]>([]);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const [customerId, setCustomerId] = useState<number | "">("");
  const [prefill, setPrefill] = useState<BookingPrefill | null>(null);
  const customers = useAsync(() => (portal ? Promise.resolve([] as Customer[]) : api.get<Customer[]>("/customers")), [portal]);
  const toast = useToast();
  const log = useRef<HTMLDivElement>(null);

  useEffect(() => {
    log.current?.scrollTo({ top: log.current.scrollHeight, behavior: "smooth" });
  }, [turns, busy]);

  const send = async (text: string) => {
    const content = text.trim();
    if (!content || busy) return;
    const next: Turn[] = [...turns, { role: "user", content }];
    setTurns(next);
    setInput("");
    setBusy(true);
    try {
      const res = await api.post<ChatResponse>(portal ? "/portal/chat" : "/ai/chat", {
        // The API keeps the last 30 messages; only role/content are sent.
        messages: next.slice(-30).map(({ role, content }) => ({ role, content: content.slice(0, 1500) })),
        customer_id: customerId || undefined,
      });
      const { reply, ...meta } = res;
      setTurns([...next, { role: "assistant", content: reply, meta }]);
    } catch (e) {
      toast("error", errorMessage(e));
      setTurns(turns);
      setInput(content);
    } finally {
      setBusy(false);
    }
  };

  const book = (d: BookingDraft) =>
    setPrefill({ vehicle_id: d.vehicle.vehicle_id, rental_date: d.rental_date, return_date: d.return_date, customer_id: d.customer_id ?? (customerId || null) });

  return (
    <div className="chat-page">
      <PageHeader title="Rental assistant"
        subtitle="Ask in plain language. It checks live availability and prices, and nothing is booked until you confirm."
        actions={<>
          {!portal && <select value={customerId} onChange={(e) => setCustomerId(Number(e.target.value) || "")} aria-label="Customer">
            <option value="">No customer selected</option>
            {(customers.data ?? []).map((c) => <option key={c.customer_id} value={c.customer_id}>{c.name}</option>)}
          </select>}
          {turns.length > 0 && <button className="btn" onClick={() => setTurns([])}><RotateCcw size={16} /> New chat</button>}
        </>} />

      <div className="chat card">
        <div className="chat-log" ref={log} aria-live="polite">
          {turns.length === 0 && (
            <motion.div className="chat-empty" initial={{ opacity: 0, y: 14 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.5, ease: EASE }}>
              <span className="bot bot-lg" aria-hidden><Bot size={32} /></span>
              <h2>Tell me about your trip</h2>
              <p className="muted">How many people, how long, what budget? I'll find what's free.</p>
              {health && !health.ai.configured && <p className="muted small">Gemini is offline, so built-in rules answer for now.</p>}
              <div className="chips" style={{ justifyContent: "center" }}>
                {SUGGESTIONS.map((s) => <button key={s} className="chip" onClick={() => send(s)}>{s}</button>)}
              </div>
            </motion.div>
          )}
          {turns.map((t, i) => (
            <Bubble key={i} role={t.role}>
              <div className="msg-bubble">{t.content}</div>
              {t.meta && (
                <div className="msg-meta">
                  <ModeBadge mode={t.meta.mode} />
                  {t.meta.tool_calls.map((c, j) => (
                    <span key={j} className={`tool ${c.ok ? "" : "tool-fail"}`} title={JSON.stringify(c.args)}>
                      {c.ok ? <Check size={12} aria-hidden /> : <X size={12} aria-label="failed" />}{c.name.replace(/_/g, " ")}
                    </span>
                  ))}
                </div>
              )}
              {t.meta && t.meta.vehicles.length > 0 && (
                <div className="vcards">{t.meta.vehicles.map((v, k) => <VehicleMini key={v.vehicle_id} v={v} i={k} />)}</div>
              )}
              {t.meta?.draft && (
                <motion.div className="draft" initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.4, delay: 0.2, ease: EASE }}>
                  <div><b>{t.meta.draft.vehicle.name}</b><div className="muted small">Booking draft, not saved yet</div></div>
                  <Route from={t.meta.draft.rental_date} to={t.meta.draft.return_date} label={`${t.meta.draft.calculation.days} day${t.meta.draft.calculation.days === 1 ? "" : "s"}`} />
                  <div className="draft-foot">
                    <span>{t.meta.draft.calculation.formula}</span>
                    <button className="btn btn-primary" onClick={() => book(t.meta!.draft!)}>Review and book</button>
                  </div>
                </motion.div>
              )}
            </Bubble>
          ))}
          {busy && <Bubble role="assistant"><div className="msg-bubble typing" role="status" aria-label="The assistant is typing"><span /><span /><span /></div></Bubble>}
        </div>
        <form className="chat-input" onSubmit={(e: FormEvent) => { e.preventDefault(); send(input); }}>
          <textarea rows={1} value={input} maxLength={1500} placeholder="Where are you going, and for how long?" aria-label="Message"
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={(e) => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); send(input); } }} />
          <button className="btn btn-primary" disabled={busy || !input.trim()}><SendHorizontal size={17} /> Send</button>
        </form>
      </div>

      <Presence>
        {prefill && <BookingDrawer portal={portal} prefill={prefill} onClose={() => setPrefill(null)}
          onBooked={(r) => setTurns((t) => [...t, { role: "assistant", content: portal
            ? `Booking #${r.rental_id} is confirmed. You'll find it under My bookings.`
            : `Booking #${r.rental_id} is saved for ${r.customer_name} (${r.status}).` }])} />}
      </Presence>
    </div>
  );
}

function Bubble({ role, children }: { role: "user" | "assistant"; children: ReactNode }) {
  return (
    <motion.div className={`msg msg-${role}`} initial={{ opacity: 0, y: 14 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.35, ease: EASE }}>
      {role === "assistant" && <span className="bot" aria-hidden><Bot size={18} /></span>}
      {role === "assistant" ? <div className="msg-col">{children}</div> : children}
    </motion.div>
  );
}

function VehicleMini({ v, i }: { v: VehicleCard; i: number }) {
  return (
    <motion.div className="vcard vcard-mini" initial={{ opacity: 0, y: 14 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.4, delay: 0.1 + i * 0.06, ease: EASE }}>
      <VehiclePhoto name={v.name} type={v.type} />
      <div className="vcard-body">
        <h3 className="vcard-name">{v.name}</h3>
        <div className="muted small">{v.seats} seats · {v.transmission} · {v.fuel_type}</div>
        <div className="vprice"><b>{money(v.rental_rate)}</b><span className="muted small"> /day</span>
          {v.estimate && <div>{money(v.estimate.total_amount)} for {v.estimate.days} day{v.estimate.days === 1 ? "" : "s"}</div>}</div>
      </div>
    </motion.div>
  );
}
