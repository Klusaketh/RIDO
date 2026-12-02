import { motion } from "framer-motion";
import { Cog, Fuel, Search, Users, X, Zap } from "lucide-react";
import { forwardRef, ReactNode, useEffect, useId, useMemo, useRef, useState } from "react";
import { api } from "../api";
import { addDays, money } from "../format";
import credits from "../vehiclePhotos.json";
import { FUEL_TYPES, TRANSMISSIONS, VEHICLE_TYPES, type Calculation, type RecommendationResponse } from "../types";
import { Counter, EASE } from "./ui";

export interface PhotoCredit { name: string; file: string; title: string; author: string; license: string; license_url: string; page: string; focus?: string }
export const PHOTOS = credits as PhotoCredit[];
const norm = (s: string) => s.toLowerCase().replace(/[^a-z0-9]+/g, " ").trim();
const BY_NAME = new Map(PHOTOS.map((p) => [norm(p.name), p]));

// --------------------------------------------------------------------- photo
const BODY: Record<string, string> = {
  Hatchback: "M14 58c0-9 5-12 16-14l20-16c5-4 10-6 18-6h34c9 0 14 3 19 10l8 13c10 2 15 6 15 14v5h-10m-34 0H58m-32 0H14z",
  Sedan: "M10 58c0-8 5-11 18-13l24-14c6-4 11-5 19-5h26c9 0 14 2 20 7l12 11c14 1 21 5 21 13v7h-12m-34 0H58m-32 0H10z",
  SUV: "M12 60c0-12 3-16 14-18l14-16c4-5 8-7 16-7h46c9 0 13 2 17 9l8 14c12 2 17 6 17 16v6h-12m-34 0H60m-32 0H12z",
  MUV: "M10 60c0-12 3-16 12-19l16-17c5-5 9-7 17-7h60c9 0 13 3 16 10l5 13c7 2 10 6 10 15v9h-12m-34 0H58m-32 0H10z",
};
const isTwo = (t: string) => t === "Bike" || t === "Scooter";

/** Drawn stand-in for vehicles without a photo (e.g. one staff just added). */
function Silhouette({ type }: { type: string }) {
  return (
    <svg viewBox="0 0 160 84" fill="none" stroke="currentColor" strokeWidth="4" strokeLinecap="round" strokeLinejoin="round" aria-hidden>
      {isTwo(type) ? <>
        <circle cx="34" cy="60" r="16" /><circle cx="126" cy="60" r="16" />
        {type === "Bike" ? <path d="M34 60 58 34h34l14 26M58 34l14 26h34M92 34l10-16h12M102 18l24 42M50 30h18" /> : <path d="M50 60h40c4-14 8-20 16-24L98 14h12l16 46M34 44c-8 2-12 8-12 16M34 44h26c4 0 6 4 6 8l2 8" />}
      </> : <>
        <path d={BODY[type] ?? BODY.Sedan} /><circle cx="42" cy="64" r="13" /><circle cx="110" cy="64" r="13" />
      </>}
    </svg>
  );
}

export function VehiclePhoto({ name, type, className = "", eager }: { name: string; type: string; className?: string; eager?: boolean }) {
  const p = BY_NAME.get(norm(name));
  const [failed, setFailed] = useState(false);
  return (
    <div className={`vphoto ${className}`}>
      {p && !failed
        ? <img src={`/vehicles/${p.file.replace(".webp", className.includes("vthumb") ? "-s.webp" : className.includes("bk-photo") ? ".webp" : "-m.webp")}`} alt={name} loading={eager ? "eager" : "lazy"} decoding="async" style={{ objectPosition: p.focus }} onError={() => setFailed(true)} />
        : <Silhouette type={type} />}
    </div>
  );
}

export function VehicleCell({ name, type = "Sedan", sub }: { name: string; type?: string; sub?: ReactNode }) {
  return (
    <div className="vcell">
      <VehiclePhoto name={name} type={type} className="vthumb" />
      <div><b>{name}</b>{sub && <div className="muted small">{sub}</div>}</div>
    </div>
  );
}

// ---------------------------------------------------------------------- card
export interface CardVehicle {
  vehicle_id: number; brand: string; model: string; type: string; rental_rate: number;
  transmission: string; seating_capacity: number; fuel_type: string; estimate?: Calculation | null;
}

export function Specs({ v }: { v: Pick<CardVehicle, "seating_capacity" | "transmission" | "fuel_type"> }) {
  const FuelIcon = v.fuel_type === "Electric" ? Zap : Fuel;
  return (
    <div className="specs">
      <span><Users size={15} aria-hidden />{v.seating_capacity} seats</span>
      <span><Cog size={15} aria-hidden />{v.transmission}</span>
      <span><FuelIcon size={15} aria-hidden />{v.fuel_type}</span>
    </div>
  );
}

interface CardProps {
  v: CardVehicle; i?: number; tag?: ReactNode; status?: ReactNode; sub?: ReactNode; action?: ReactNode; footer?: ReactNode; layout?: boolean;
}

/** Forwards its ref so AnimatePresence can measure cards while a filter removes them. */
export const VehicleCard = forwardRef<HTMLElement, CardProps>(function VehicleCard({ v, i = 0, tag, status, sub, action, footer, layout }, ref) {
  return (
    <motion.article ref={ref} className="vcard" layout={layout ? "position" : false}
      initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, scale: 0.96, transition: { duration: 0.15 } }}
      whileHover={{ y: -5 }} transition={{ duration: 0.4, ease: EASE, delay: Math.min(i, 9) * 0.035, y: { duration: 0.35, ease: EASE } }}>
      <VehiclePhoto name={`${v.brand} ${v.model}`} type={v.type} eager={i < 4} />
      <div className="vcard-tags"><span>{status}</span><span>{tag}</span></div>
      <div className="vcard-body">
        <h3 className="vcard-name"><small>{v.brand} · {v.type}</small>{v.model}</h3>
        <Specs v={v} />
        {sub}
        <div className="vcard-foot">
          <div className="vprice">
            <b>{money(v.rental_rate)}</b><span className="muted small"> /day</span>
            {v.estimate && <div><Counter value={v.estimate.total_amount} format={money} /> for {v.estimate.days} day{v.estimate.days === 1 ? "" : "s"}</div>}
          </div>
          {action}
        </div>
      </div>
      {footer}
    </motion.article>
  );
});

// ------------------------------------------------------------------- filters
export type Sort = "price_asc" | "price_desc" | "popular" | "recommended";
export interface Filters { q: string; type: string; fuel: string; transmission: string; seats: number; max: number; sort: Sort }
export const NO_FILTERS: Filters = { q: "", type: "", fuel: "", transmission: "", seats: 0, max: 0, sort: "recommended" };

/** Filtering a list that's already loaded is presentation; prices, availability and match scores all come from the API. */
export function useVehicleFilters<T extends CardVehicle & { plate_number?: string; popularity_rank?: number | null; total_rentals?: number | null }>(
  list: T[] | null, { start, days = 1, endpoint }: { start: string; days?: number; endpoint: string },
) {
  const [f, setF] = useState<Filters>(NO_FILTERS);
  const [scores, setScores] = useState<Map<number, number>>(new Map());
  const [scoring, setScoring] = useState(true);
  const first = useRef(true);
  const ceiling = useMemo(() => Math.ceil(Math.max(1000, ...(list ?? []).map((v) => v.rental_rate)) / 500) * 500, [list]);
  const { sort, type, transmission, seats, max } = f;
  // "Recommended" needs a trip to score against: the chosen filters, else a group of four on a mid-range budget.
  const trip = { people: seats || (type === "Bike" || type === "Scooter" ? 2 : 4), budget: max || 4000 };
  const { people, budget } = trip;

  useEffect(() => {
    if (sort !== "recommended") return setScoring(false);
    let live = true;
    setScoring(true);
    // Typing and dragging are debounced; the first load isn't, so it runs alongside the vehicle list.
    const t = setTimeout(() => {
      first.current = false;
      api.post<RecommendationResponse>(endpoint, {
        budget_per_day: budget, passengers: people, duration_days: Math.min(90, Math.max(1, days)), start_date: start || undefined,
        vehicle_type: type || undefined, transmission: transmission || undefined, explain: false, top_n: 50,
      }).then((r) => live && setScores(new Map(r.recommendations.map((x) => [x.vehicle.vehicle_id, x.match_score]))))
        .catch(() => live && setScores(new Map()))
        .finally(() => live && setScoring(false));
    }, first.current ? 0 : 250);
    return () => { live = false; clearTimeout(t); };
  }, [sort, type, transmission, people, budget, start, days, endpoint]);

  const rows = useMemo(() => {
    const q = norm(f.q);
    const pop = (v: T) => v.popularity_rank ?? -(v.total_rentals ?? 0);
    const out = (list ?? []).filter((v) =>
      (!q || norm(`${v.brand} ${v.model} ${v.type} ${v.fuel_type} ${v.plate_number ?? ""}`).includes(q))
      && (!f.type || v.type === f.type) && (!f.fuel || v.fuel_type === f.fuel) && (!f.transmission || v.transmission === f.transmission)
      && v.seating_capacity >= f.seats && (!f.max || v.rental_rate <= f.max));
    const by: Record<Sort, (a: T, b: T) => number> = {
      price_asc: (a, b) => a.rental_rate - b.rental_rate,
      price_desc: (a, b) => b.rental_rate - a.rental_rate,
      popular: (a, b) => pop(a) - pop(b),
      recommended: (a, b) => (scores.get(b.vehicle_id) ?? -1) - (scores.get(a.vehicle_id) ?? -1) || a.rental_rate - b.rental_rate,
    };
    return out.sort(by[f.sort]);
  }, [list, f, scores]);

  // Cards stay put (and unclickable) until their order is final, so nothing moves under the cursor.
  return { f, setF, rows, ceiling, trip, scoring, ready: !scoring || scores.size > 0, score: (id: number) => (f.sort === "recommended" ? scores.get(id) : undefined) };
}

export function VehicleToolbar({ f, setF, ceiling, count, trip, children }: {
  f: Filters; setF: (f: Filters) => void; ceiling: number; count: number; trip: { people: number; budget: number }; children?: ReactNode;
}) {
  const id = useId();
  const set = <K extends keyof Filters>(k: K, v: Filters[K]) => setF({ ...f, [k]: v });
  const dirty = f.q || f.type || f.fuel || f.transmission || f.seats || f.max;
  return (
    <div className="toolbar">
      <div className="types" role="group" aria-label="Vehicle type">
        {["", ...VEHICLE_TYPES].map((t) => (
          <button key={t} type="button" className="type-btn" aria-pressed={f.type === t} onClick={() => set("type", t)}>
            {f.type === t && <motion.span layoutId={`type${id}`} className="type-pill" transition={{ duration: 0.35, ease: EASE }} />}
            <span>{t || "All"}</span>
          </button>
        ))}
      </div>
      <div className="toolbar-row">
        <div className="searchfield"><Search size={17} aria-hidden />
          <input type="search" value={f.q} onChange={(e) => set("q", e.target.value)} placeholder="Search brand or model" aria-label="Search vehicles" /></div>
        <select value={f.fuel} onChange={(e) => set("fuel", e.target.value)} aria-label="Fuel"><option value="">Any fuel</option>{FUEL_TYPES.map((t) => <option key={t}>{t}</option>)}</select>
        <select value={f.transmission} onChange={(e) => set("transmission", e.target.value)} aria-label="Transmission"><option value="">Any gearbox</option>{TRANSMISSIONS.map((t) => <option key={t}>{t}</option>)}</select>
        <select value={f.seats} onChange={(e) => set("seats", Number(e.target.value))} aria-label="Seats"><option value={0}>Any seats</option>{[2, 4, 5, 7].map((n) => <option key={n} value={n}>{n}+ seats</option>)}</select>
        <label className="price-filter">Up to
          <input type="range" min={500} max={ceiling} step={250} value={f.max || ceiling} aria-label="Maximum price per day"
            onChange={(e) => set("max", Number(e.target.value) >= ceiling ? 0 : Number(e.target.value))} />
          <b>{f.max ? money(f.max) : "Any"}</b>
        </label>
      </div>
      <div className="toolbar-row">
        {children}
        <span className="result-count" role="status">{count} vehicle{count === 1 ? "" : "s"}{f.sort === "recommended" && `, scored for ${trip.people} people and ${money(trip.budget)} a day`}</span>
        {dirty ? <button type="button" className="btn btn-sm btn-ghost" onClick={() => setF({ ...NO_FILTERS, sort: f.sort })}><X size={14} /> Clear filters</button> : null}
        <div className="spacer" />
        <select value={f.sort} onChange={(e) => set("sort", e.target.value as Sort)} aria-label="Sort by">
          <option value="recommended">Recommended first</option><option value="price_asc">Price: low to high</option>
          <option value="price_desc">Price: high to low</option><option value="popular">Most popular</option>
        </select>
      </div>
    </div>
  );
}

/** Whole days between two dates, for the score request; billed days and prices always come from the API. */
export const tripDays = (start: string, end: string) => Math.max(1, Math.round((Date.parse(end) - Date.parse(start)) / 86400000) || 1);

/** Keeps the return date after the pick-up date. */
export const fixEnd = (start: string, end: string) => (end < start ? addDays(start, 1) : end);
