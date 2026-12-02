import { AnimatePresence, motion } from "framer-motion";
import { Search, Sparkles } from "lucide-react";
import { FormEvent, useState } from "react";
import { api, errorMessage } from "../api";
import { BookingDrawer, type BookingPrefill } from "../components/booking";
import { Badge, Busy, EASE, Empty, ModeBadge, PageHeader, Presence, Skeleton } from "../components/ui";
import { VehicleCard } from "../components/vehicles";
import { date, money, titleCase } from "../format";
import type { SearchResponse } from "../types";

const EXAMPLES = ["Automatic SUV under 3500 this weekend", "7 seater for 4 days from tomorrow", "Electric scooter today", "Luxury car next weekend", "Cheapest car for 5 people tomorrow"];

/** Turns the validated filter object into chips people can read. */
function chips(f: Record<string, unknown>): string[] {
  const out: string[] = [];
  for (const [k, v] of Object.entries(f)) {
    if (v == null || v === "none" || (Array.isArray(v) && !v.length) || ["start_date", "end_date", "date_phrase"].includes(k)) continue;
    if (k === "vehicle_types") out.push((v as string[]).length >= 5 ? "Any car" : (v as string[]).join(" or "));
    else if (k === "max_daily_rate") out.push(`Up to ${money(Number(v))}/day`);
    else if (k === "min_daily_rate") out.push(`From ${money(Number(v))}/day`);
    else if (k === "min_seats") out.push(`${v}+ seats`);
    else if (k === "duration_days") out.push(`${v} day${v === 1 ? "" : "s"}`);
    else if (k === "sort") { if (v !== "price_asc") out.push(`Sorted by ${String(v).replace(/_/g, " ").replace("desc", "(high to low)")}`); }
    else out.push(titleCase(String(v)));
  }
  return out;
}

export default function SmartSearch({ portal = false }: { portal?: boolean }) {
  const [query, setQuery] = useState("");
  const [res, setRes] = useState<SearchResponse | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [prefill, setPrefill] = useState<BookingPrefill | null>(null);

  const run = async (q: string) => {
    if (q.trim().length < 2) return;
    setQuery(q);
    setBusy(true);
    setErr(null);
    try {
      setRes(await api.post<SearchResponse>(portal ? "/portal/search" : "/ai/search", { query: q.trim() }));
    } catch (e) {
      setErr(errorMessage(e));
    } finally {
      setBusy(false);
    }
  };

  return (
    <div>
      <PageHeader title="Smart search" subtitle="Say what you need in one sentence. It becomes exact filters, then searches live availability." />
      <form className="ai-search" onSubmit={(e: FormEvent) => { e.preventDefault(); run(query); }} role="search">
        <Sparkles size={22} aria-hidden />
        <input value={query} onChange={(e) => setQuery(e.target.value)} maxLength={300} autoFocus aria-label="Describe the vehicle you need"
          placeholder="Automatic SUV for 5 people under ₹3,500 this weekend" />
        <button className="btn btn-primary" disabled={busy || query.trim().length < 2}><Busy on={busy} label="Searching…"><Search size={17} /> Search</Busy></button>
      </form>
      <div className="chips" style={{ marginBottom: 22 }}>{EXAMPLES.map((x) => <button key={x} className="chip" onClick={() => run(x)} disabled={busy}>{x}</button>)}</div>
      {err && <div className="alert alert-error" role="alert">{err}</div>}
      {busy && !res && <Skeleton kind="cards" n={4} />}
      {res && (
        <div className={busy ? "refetching" : ""}>
          <motion.div key={res.query} className="interp card" initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.35, ease: EASE }}>
            <div className="row gap-sm wrap"><ModeBadge mode={res.mode} /><span>Understood as</span></div>
            <div className="chips mt">
              <span className="chip chip-static">{date(res.period.start)}{res.period.end !== res.period.start && ` to ${date(res.period.end)}`}</span>
              {chips(res.filters).map((c, i) => (
                <motion.span key={c} className="chip chip-static" initial={{ opacity: 0, scale: 0.85 }} animate={{ opacity: 1, scale: 1 }} transition={{ delay: 0.08 + i * 0.06, duration: 0.3, ease: EASE }}>{c}</motion.span>
              ))}
            </div>
          </motion.div>
          <h3 className="section-title" role="status">{res.count} vehicle{res.count === 1 ? "" : "s"} free</h3>
          {res.results.length === 0 ? <Empty icon={Search}>Nothing free matches. Try a higher budget, fewer seats or other dates.</Empty> : (
            <div className="vgrid">
              <AnimatePresence mode="popLayout">
                {res.results.map((v, i) => (
                  <VehicleCard key={v.vehicle_id} v={v} i={i} layout status={<Badge><span className="dot dot-good" />Free</Badge>}
                    action={<button className="btn btn-primary" aria-label={`Book ${v.brand} ${v.model}`}
                      onClick={() => setPrefill({ vehicle_id: v.vehicle_id, rental_date: res.period.start, return_date: res.period.end })}>Book</button>} />
                ))}
              </AnimatePresence>
            </div>
          )}
        </div>
      )}
      <Presence>{prefill && <BookingDrawer portal={portal} prefill={prefill} onClose={() => setPrefill(null)} onBooked={() => run(query)} />}</Presence>
    </div>
  );
}
