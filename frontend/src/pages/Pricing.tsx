import { motion } from "framer-motion";
import { Check, ChevronDown, RotateCw, Tag } from "lucide-react";
import { useState } from "react";
import { api, errorMessage } from "../api";
import { Meter } from "../components/charts";
import { Accordion, Badge, Delta, EASE, Empty, ErrorBox, ModeBadge, PageHeader, Reveal, Skeleton, useAsync, useConfirm, useToast } from "../components/ui";
import { VehiclePhoto } from "../components/vehicles";
import { date, money } from "../format";
import { VEHICLE_TYPES, type PricingResponse, type PricingResult } from "../types";

export default function Pricing() {
  const [type, setType] = useState("");
  const [onlyChanges, setOnlyChanges] = useState(true);
  const { data, error, loading, reload } = useAsync(
    () => api.post<PricingResponse>("/ai/pricing", { vehicle_type: type || undefined }), [type]);
  const [applied, setApplied] = useState<Record<number, number>>({});
  const confirm = useConfirm();
  const toast = useToast();

  const apply = async (r: PricingResult) => {
    const ok = await confirm({
      title: "Approve this price?", confirmLabel: "Apply price",
      message: <>Change <b>{r.name}</b> from <b>{money(r.current_price)}</b> to <b>{money(r.suggested_price)}</b> per day.
        <p className="muted small">Applies to new bookings only. Confidence is {r.confidence}: {r.data_quality}.</p></>,
    });
    if (!ok) return;
    try {
      await api.post(`/vehicles/${r.vehicle_id}/rate`, { rental_rate: r.suggested_price, confirm: true, reason: "AI pricing suggestion" });
      setApplied((a) => ({ ...a, [r.vehicle_id]: r.suggested_price }));
      toast("success", `${r.name} is now ${money(r.suggested_price)} a day`);
    } catch (e) {
      toast("error", errorMessage(e));
    }
  };

  const recalc = () => { setApplied({}); reload(); };
  const rows = (data?.results ?? []).filter((r) => !onlyChanges || r.difference_pct !== 0);

  return (
    <div>
      <PageHeader title="Pricing intelligence" subtitle="Suggestions from real demand. No price changes until you approve it."
        actions={<button className="btn" onClick={recalc} disabled={loading}><RotateCw size={16} /> Recalculate</button>} />
      <div className="filters">
        <select value={type} onChange={(e) => setType(e.target.value)} aria-label="Type">
          <option value="">All types</option>{VEHICLE_TYPES.map((t) => <option key={t}>{t}</option>)}
        </select>
        <label className="check"><input type="checkbox" checked={onlyChanges} onChange={(e) => setOnlyChanges(e.target.checked)} /> Only suggested changes</label>
        {data && <><div className="spacer" /><ModeBadge mode={data.mode} /><span className="muted small">As of {date(data.as_of)}</span></>}
      </div>
      {error && <ErrorBox message={error} onRetry={reload} />}
      {!data && !error ? <div className="price-cards">{[0, 1, 2, 3].map((i) => <Skeleton key={i} kind="card" n={6} />)}</div> : data && (
        <div className={loading ? "refetching" : ""}>
          {rows.length === 0 ? <div className="card"><Empty icon={Tag}>Every price is in line with demand.</Empty></div>
            : <div className="price-cards">{rows.map((r, i) => <PriceCard key={r.vehicle_id} r={r} i={i} done={applied[r.vehicle_id] != null} onApply={() => apply(r)} />)}</div>}
          <p className="muted small mt">How it works: {data.method}</p>
        </div>
      )}
    </div>
  );
}

function PriceCard({ r, i, done, onApply }: { r: PricingResult; i: number; done: boolean; onApply: () => void }) {
  const [open, setOpen] = useState(false);
  const max = Math.max(r.current_price, r.suggested_price);
  const bar = (v: number, cls: string, delay: number) => (
    <div className="pbar-track"><motion.div className={`pbar-fill ${cls}`} style={{ width: `${(v / max) * 100}%` }} initial={{ scaleX: 0 }} animate={{ scaleX: 1 }} transition={{ duration: 0.7, ease: EASE, delay }} /></div>
  );
  return (
    <Reveal i={i} className="card pcard">
      <div className="pcard-head">
        <VehiclePhoto className="vthumb" name={r.name} type={r.type} />
        <div style={{ flex: 1, minWidth: 0 }}><h3>{r.name}</h3><div className="muted small">{r.type} · <span className="mono">{r.plate_number}</span></div></div>
        <Delta pct={r.difference_pct} />
      </div>
      <div className="pbars">
        <div className="pbar"><span>{done ? "Was" : "Current"}</span>{bar(r.current_price, "", 0.1)}<b>{money(r.current_price)}</b></div>
        <div className="pbar"><span>{done ? "Now" : "Suggested"}</span>{bar(r.suggested_price, "pbar-new", 0.22)}<b>{money(r.suggested_price)}</b></div>
      </div>
      <p>{r.reasoning}</p>
      <div className="util mt-sm"><span className="muted small">Booked {(r.utilisation_90d * 100).toFixed(0)}% of 90 days</span><Meter value={r.utilisation_90d * 100} label="Utilisation over 90 days" /><span className="muted small">{r.type} average {(r.category_utilisation_90d * 100).toFixed(0)}%</span></div>
      <Accordion open={open}>
        <ul className="factors">
          {r.factors.length === 0 && <li>Nothing suggests a change.</li>}
          {r.factors.map((f, k) => <li key={k}><span className={`num ${f.adjustment_pct > 0 ? "tone-good" : "tone-bad"}`}>{f.adjustment_pct > 0 ? "+" : ""}{f.adjustment_pct}%</span><span>{f.reason}</span></li>)}
        </ul>
        <div className="muted small">
          {r.bookings_30d} bookings in 30 days, {r.bookings_90d} in 90. Demand for this type {r.demand_trend_pct >= 0 ? "up" : "down"} {Math.abs(r.demand_trend_pct)}%. Typical {r.type} price {money(r.category_median_price)}.
        </div>
        {r.notes.map((n, k) => <p key={k} className="small">{n}</p>)}
      </Accordion>
      <div className="pcard-foot">
        <button className="btn btn-sm btn-ghost" aria-expanded={open} onClick={() => setOpen(!open)}>
          <ChevronDown size={15} style={{ transform: open ? "rotate(180deg)" : undefined, transition: "transform 0.25s" }} /> {open ? "Hide factors" : "Why this price?"}
        </button>
        <span className="row gap-sm">
          <Badge tone={r.confidence === "high" ? "good" : r.confidence === "medium" ? "info" : "neutral"}>{r.confidence} confidence</Badge>
          {done ? <Badge tone="good"><Check size={13} /> Applied</Badge> : r.difference_pct !== 0 && <button className="btn btn-sm btn-primary" onClick={onApply}>Apply</button>}
        </span>
      </div>
    </Reveal>
  );
}
