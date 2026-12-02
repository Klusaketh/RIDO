import { motion } from "framer-motion";
import { Star } from "lucide-react";
import { FormEvent, useState } from "react";
import { api, errorMessage } from "../api";
import { useApp } from "../App";
import { BookingDrawer, type BookingPrefill } from "../components/booking";
import { Meter } from "../components/charts";
import { Badge, Busy, Counter, EASE, Empty, Field, ModeBadge, PageHeader, Presence, Reveal, Skeleton, useAsync } from "../components/ui";
import { Specs, VehiclePhoto } from "../components/vehicles";
import { date, money } from "../format";
import { TRANSMISSIONS, VEHICLE_TYPES, type Customer, type RecommendationResponse } from "../types";

function Score({ value }: { value: number }) {
  return (
    <div className="score" role="img" aria-label={`Match score ${value} out of 100`}>
      <svg viewBox="0 0 78 78" fill="none" aria-hidden>
        <circle cx="39" cy="39" r="34" stroke="var(--surface-3)" strokeWidth="7" />
        <motion.circle cx="39" cy="39" r="34" stroke="var(--series-1)" strokeWidth="7" strokeLinecap="round"
          initial={{ pathLength: 0 }} animate={{ pathLength: value / 100 }} transition={{ duration: 0.9, ease: EASE, delay: 0.15 }} />
      </svg>
      <div><b><Counter value={value} format={(n) => String(Math.round(n))} /></b><small>/100</small></div>
    </div>
  );
}

export default function Recommend({ portal = false }: { portal?: boolean }) {
  const { today } = useApp();
  const [budget, setBudget] = useState(3000);
  const [passengers, setPassengers] = useState(4);
  const [days, setDays] = useState(3);
  const [start, setStart] = useState("");
  const [type, setType] = useState("");
  const [trans, setTrans] = useState("");
  const [customerId, setCustomerId] = useState<number | "">("");
  const customers = useAsync(() => (portal ? Promise.resolve([] as Customer[]) : api.get<Customer[]>("/customers")), [portal]);
  const [res, setRes] = useState<RecommendationResponse | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [prefill, setPrefill] = useState<BookingPrefill | null>(null);

  const submit = async (e?: FormEvent) => {
    e?.preventDefault();
    setBusy(true);
    setErr(null);
    try {
      setRes(await api.post<RecommendationResponse>(portal ? "/portal/recommendations" : "/ai/recommendations", {
        budget_per_day: budget, passengers, duration_days: days,
        start_date: start || undefined, vehicle_type: type || undefined, transmission: trans || undefined,
        customer_id: customerId || undefined,
      }));
    } catch (e2) {
      setErr(errorMessage(e2));
    } finally {
      setBusy(false);
    }
  };

  return (
    <div>
      <PageHeader title="Recommendations" subtitle="Every vehicle gets a score out of 100 you can check line by line. The AI explains the score; it never changes it." />
      <div className="grid-1-2">
        <form className="card stack" onSubmit={submit}>
          <Field label="Budget per day (₹)"><input type="number" min={1} value={budget || ""} onChange={(e) => setBudget(Number(e.target.value))} required /></Field>
          <div className="row gap">
            <Field label="Passengers"><input type="number" min={1} max={60} value={passengers || ""} onChange={(e) => setPassengers(Number(e.target.value))} required /></Field>
            <Field label="Days"><input type="number" min={1} max={90} value={days || ""} onChange={(e) => setDays(Number(e.target.value))} required /></Field>
          </div>
          <Field label="Start date" hint="Leave empty for today"><input type="date" value={start} min={today} onChange={(e) => setStart(e.target.value)} /></Field>
          <div className="row gap">
            <Field label="Type"><select value={type} onChange={(e) => setType(e.target.value)}><option value="">Any</option>{VEHICLE_TYPES.map((t) => <option key={t}>{t}</option>)}</select></Field>
            <Field label="Transmission"><select value={trans} onChange={(e) => setTrans(e.target.value)}><option value="">Any</option>{TRANSMISSIONS.map((t) => <option key={t}>{t}</option>)}</select></Field>
          </div>
          {!portal && <Field label="Customer" hint="Optional. Uses their rental history">
            <select value={customerId} onChange={(e) => setCustomerId(Number(e.target.value) || "")}>
              <option value="">None</option>
              {(customers.data ?? []).map((c) => <option key={c.customer_id} value={c.customer_id}>{c.name}</option>)}
            </select>
          </Field>}
          <button className="btn btn-primary btn-block" disabled={busy}><Busy on={busy} label="Scoring…"><Star size={17} /> Recommend</Busy></button>
        </form>

        <div className={busy && res ? "refetching" : ""}>
          {err && <div className="alert alert-error" role="alert">{err}</div>}
          {!res ? (busy ? <Skeleton kind="card" n={10} /> : <div className="card"><Empty icon={Star}>Fill in the trip and press Recommend to see your best matches.</Empty></div>) : (
            <>
              <div className="card interp">
                <div className="row gap-sm wrap"><ModeBadge mode={res.mode} /><span className="muted small">
                  {date(res.period.start)} to {date(res.period.end)}{res.considered != null && `, ${res.considered} free vehicle${res.considered === 1 ? "" : "s"} compared`}</span></div>
                <p style={{ marginTop: 12 }}>{res.summary}</p>
              </div>
              {res.recommendations.map((r, i) => (
                <Reveal key={`${res.period.start}-${r.vehicle.vehicle_id}-${r.match_score}`} i={i * 2} className="card rec">
                  <div style={{ position: "relative", alignSelf: "start" }}>
                    <VehiclePhoto name={`${r.vehicle.brand} ${r.vehicle.model}`} type={r.vehicle.type} eager />
                    {i === 0 && <span className="rec-tag"><Badge tone="accent-solid"><Star size={12} /> Best match</Badge></span>}
                  </div>
                  <div className="rec-body">
                    <div className="bk-title">
                      <div><h3 className="vcard-name"><small>{r.vehicle.brand} · {r.vehicle.type}</small>{r.vehicle.model}</h3>
                        <div className="vprice mt-sm"><b>{money(r.vehicle.rental_rate)}</b><span className="muted small"> /day</span><div>{money(r.estimate.total_amount)} for {r.estimate.days} day{r.estimate.days === 1 ? "" : "s"}</div></div></div>
                      <Score value={r.match_score} />
                    </div>
                    <Specs v={r.vehicle} />
                    <p className="rec-why">{r.explanation}</p>
                    <div className="breakdown">
                      {Object.entries(r.breakdown).map(([k, v]) => (
                        <div key={k} className="breakdown-row">
                          <span className="small">{k}</span>
                          <Meter value={v} max={res.criteria[k] ?? 10} label={k} />
                          <span className="small muted num">{Math.round(v)}/{res.criteria[k]}</span>
                        </div>
                      ))}
                    </div>
                    <button className="btn btn-primary" onClick={() => setPrefill({
                      vehicle_id: r.vehicle.vehicle_id, rental_date: res.period.start, return_date: res.period.end, customer_id: customerId || null,
                    })}>Book {r.vehicle.model}</button>
                  </div>
                </Reveal>
              ))}
            </>
          )}
        </div>
      </div>
      <Presence>{prefill && <BookingDrawer portal={portal} prefill={prefill} onClose={() => setPrefill(null)} onBooked={() => submit()} />}</Presence>
    </div>
  );
}
