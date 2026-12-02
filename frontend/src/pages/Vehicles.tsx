import { AnimatePresence } from "framer-motion";
import { CircleCheck, Plus, Star, TriangleAlert, X } from "lucide-react";
import { FormEvent, useState } from "react";
import { api, errorMessage, fieldErrors } from "../api";
import { useApp } from "../App";
import {
  Badge, Busy, Empty, ErrorBox, Field, Modal, PageHeader, Presence, Skeleton, Tabs, useAsync, useConfirm, useToast,
} from "../components/ui";
import { BookingDrawer, type BookingPrefill } from "../components/booking";
import { fixEnd, NO_FILTERS, tripDays, useVehicleFilters, VehicleCard, VehicleCell, VehicleToolbar } from "../components/vehicles";
import { addDays, count, date, money } from "../format";
import {
  FUEL_TYPES, TRANSMISSIONS, VEHICLE_STATUSES, VEHICLE_TYPES,
  type Conflict, type Vehicle, type VehicleInput,
} from "../types";

export default function Vehicles() {
  const { today } = useApp();
  const [status, setStatus] = useState("");
  const [from, setFrom] = useState("");
  const [to, setTo] = useState("");
  const [view, setView] = useState<"cards" | "table">("cards");
  const dated = !!from && to >= from;
  const { data, error, loading, reload } = useAsync(
    () => api.get<Vehicle[]>("/vehicles", { status, from: dated ? from : "", to: dated ? to : "" }), [status, from, to]);
  const { f, setF, rows, ceiling, trip, score, scoring, ready } = useVehicleFilters(data, { start: dated ? from : "", days: dated ? tripDays(from, to) : 1, endpoint: "/ai/recommendations" });
  const [editing, setEditing] = useState<Vehicle | "new" | null>(null);
  const [checking, setChecking] = useState<Vehicle | null>(null);
  const [booking, setBooking] = useState<BookingPrefill | null>(null);
  const confirm = useConfirm();
  const toast = useToast();

  const remove = async (v: Vehicle) => {
    const ok = await confirm({
      title: "Delete this vehicle?", danger: true, confirmLabel: "Delete",
      message: <><b>{v.brand} {v.model}</b> ({v.plate_number}) will be removed. Vehicles with rental history are kept for invoices and can't be deleted.</>,
    });
    if (!ok) return;
    try {
      await api.del(`/vehicles/${v.vehicle_id}`);
      toast("success", "Vehicle deleted");
      reload();
    } catch (e) {
      toast("error", errorMessage(e));
    }
  };

  const book = (v: Vehicle) => setBooking({ vehicle_id: v.vehicle_id, ...(dated ? { rental_date: from, return_date: to } : {}) });
  const dot = (v: Vehicle) => <Badge><span className={`dot ${v.availability_status === "Available" ? "dot-good" : v.availability_status === "Rented" ? "dot-info" : "dot-warn"}`} />{dated ? "Free for dates" : v.availability_status}</Badge>;
  const service = (v: Vehicle) => {
    const late = v.next_service_due && v.next_service_due < today;
    return <span className={late ? "tone-bad" : ""}>{late ? "Service overdue since " : "Next service "}{date(v.next_service_due)}</span>;
  };
  const actions = (v: Vehicle) => <>
    <button className="btn btn-sm" onClick={() => setChecking(v)}>Availability</button>
    <button className="btn btn-sm" onClick={() => setEditing(v)}>Edit</button>
    <button className="btn btn-sm" onClick={() => remove(v)}>Delete</button>
  </>;

  return (
    <div>
      <PageHeader title="Vehicles" subtitle="Your fleet, live. Pick dates to see only what's free for the whole period."
        actions={<>
          <Tabs value={view} onChange={setView} options={[{ value: "cards", label: "Cards" }, { value: "table", label: "Table" }]} />
          <button className="btn btn-primary" onClick={() => setEditing("new")}><Plus size={17} /> Add vehicle</button>
        </>} />

      <VehicleToolbar f={f} setF={setF} ceiling={ceiling} count={rows.length} trip={trip}>
        <select value={status} onChange={(e) => setStatus(e.target.value)} aria-label="Status">
          <option value="">Any status</option>{VEHICLE_STATUSES.map((t) => <option key={t}>{t}</option>)}
        </select>
        <div className="date-range">
          <input type="date" aria-label="Free from" value={from} min={today} onChange={(e) => { setFrom(e.target.value); setTo(fixEnd(e.target.value, to)); }} />
          <span className="muted small">to</span>
          <input type="date" aria-label="Free until" value={to} min={from || today} onChange={(e) => { setTo(e.target.value); if (!from) setFrom(today); }} />
          {from && <button className="icon-btn" aria-label="Clear dates" onClick={() => { setFrom(""); setTo(""); }}><X size={16} /></button>}
        </div>
      </VehicleToolbar>

      {error && <ErrorBox message={error} onRetry={reload} />}
      {(!data || !ready) && !error ? <Skeleton kind="cards" n={8} /> : data && (rows.length === 0
        ? <div className="card"><Empty action={<button className="btn" onClick={() => { setF({ ...NO_FILTERS, sort: f.sort }); setStatus(""); setFrom(""); setTo(""); }}>Clear all filters</button>}>No vehicle matches these filters.</Empty></div>
        : view === "cards" ? (
          <div className={`vgrid ${loading || scoring ? "refetching" : ""}`}>
            <AnimatePresence mode="popLayout">
              {rows.map((v, i) => (
                <VehicleCard key={v.vehicle_id} v={v} i={i} layout status={dot(v)}
                  tag={score(v.vehicle_id) != null && i < 3 ? <Badge><Star size={12} />{score(v.vehicle_id)}/100</Badge> : undefined}
                  sub={<div className="muted small"><span className="mono">{v.plate_number}</span> · {count(v.total_rentals ?? 0)} rentals<br />{service(v)}</div>}
                  action={<button className="btn btn-primary" aria-label={`Book ${v.brand} ${v.model}`} onClick={() => book(v)}>Book</button>}
                  footer={<div className="vcard-actions">{actions(v)}</div>} />
              ))}
            </AnimatePresence>
          </div>
        ) : (
          <div className={`card card-flush ${loading ? "refetching" : ""}`}>
            <div className="table-wrap">
              <table className="table">
                <thead><tr><th>Vehicle</th><th>Plate</th><th>Specs</th><th className="num">Rate / day</th><th className="num">Rentals</th><th>Service</th><th>Status</th><th /></tr></thead>
                <tbody>
                  {rows.map((v) => (
                    <tr key={v.vehicle_id}>
                      <td><VehicleCell name={`${v.brand} ${v.model}`} type={v.type} sub={v.type} /></td>
                      <td className="mono">{v.plate_number}</td>
                      <td className="muted small">{v.seating_capacity} seats · {v.transmission} · {v.fuel_type}</td>
                      <td className="num">{money(v.rental_rate)}</td>
                      <td className="num">{count(v.total_rentals ?? 0)}</td>
                      <td className="small">{service(v)}</td>
                      <td><Badge value={v.availability_status} /></td>
                      <td className="row-actions"><button className="btn btn-sm btn-primary" onClick={() => book(v)}>Book</button> {actions(v)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        ))}

      <Presence>
        {editing && <VehicleForm key="form" vehicle={editing === "new" ? null : editing} onClose={() => setEditing(null)}
          onSaved={() => { setEditing(null); reload(); }} />}
        {checking && <AvailabilityModal key="check" vehicle={checking} onClose={() => setChecking(null)} />}
        {booking && <BookingDrawer key="book" prefill={booking} onClose={() => setBooking(null)} onBooked={reload} />}
      </Presence>
    </div>
  );
}

// ------------------------------------------------------------------ form
const EMPTY: VehicleInput = {
  plate_number: "", brand: "", model: "", type: "Hatchback", rental_rate: 0, transmission: "Manual",
  seating_capacity: 5, fuel_type: "Petrol", last_service_date: null, next_service_due: null,
};

function VehicleForm({ vehicle, onClose, onSaved }: { vehicle: Vehicle | null; onClose: () => void; onSaved: () => void }) {
  const [f, setF] = useState<VehicleInput>(() => {
    if (!vehicle) return EMPTY;
    const { vehicle_id: _a, availability_status: _b, created_at: _c, total_rentals: _d, estimate: _e, ...rest } = vehicle;
    return rest;
  });
  const [errs, setErrs] = useState<Record<string, string>>({});
  const [busy, setBusy] = useState(false);
  const [formError, setFormError] = useState<string | null>(null);
  const toast = useToast();
  const confirm = useConfirm();
  const set = <K extends keyof VehicleInput>(k: K, v: VehicleInput[K]) => setF((p) => ({ ...p, [k]: v }));

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    setBusy(true);
    setErrs({});
    setFormError(null);
    try {
      if (!vehicle) {
        await api.post("/vehicles", f);
        toast("success", "Vehicle added");
      } else {
        // Prices can only change through the confirmed /rate endpoint; everything else is a PATCH.
        const { rental_rate, ...rest } = f;
        const changed = Object.fromEntries(
          Object.entries(rest).filter(([k, v]) => (vehicle as unknown as Record<string, unknown>)[k] !== v),
        );
        if (Object.keys(changed).length) await api.patch(`/vehicles/${vehicle.vehicle_id}`, changed);
        if (rental_rate !== vehicle.rental_rate) {
          const ok = await confirm({
            title: "Change daily rate",
            message: <>Change the rate from <b>{money(vehicle.rental_rate)}</b> to <b>{money(rental_rate)}</b> per day? Applies to new bookings only — existing bookings keep their agreed price.</>,
            confirmLabel: "Change rate",
          });
          if (ok) await api.post(`/vehicles/${vehicle.vehicle_id}/rate`, { rental_rate, confirm: true });
          else if (!Object.keys(changed).length) { setBusy(false); return; }
        }
        toast("success", "Vehicle updated");
      }
      onSaved();
    } catch (err) {
      const fe = fieldErrors(err);
      setErrs(fe);
      if (!Object.keys(fe).length || fe._) setFormError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  return (
    <Modal title={vehicle ? `Edit ${vehicle.brand} ${vehicle.model}` : "Add vehicle"} onClose={onClose}
      footer={<>
        <button className="btn" onClick={onClose} type="button">Cancel</button>
        <button className="btn btn-primary" form="vehicle-form" disabled={busy}><Busy on={busy} label="Saving…">Save</Busy></button>
      </>}>
      <form id="vehicle-form" className="form-grid" onSubmit={submit}>
        {formError && <div className="alert alert-error field-span">{formError}</div>}
        <Field label="Plate number" error={errs.plate_number} hint="e.g. TS09EA1234">
          <input value={f.plate_number} onChange={(e) => set("plate_number", e.target.value.toUpperCase())} required />
        </Field>
        <Field label="Type" error={errs.type}>
          <select value={f.type} onChange={(e) => set("type", e.target.value as VehicleInput["type"])}>
            {VEHICLE_TYPES.map((t) => <option key={t}>{t}</option>)}
          </select>
        </Field>
        <Field label="Brand" error={errs.brand}>
          <input value={f.brand} onChange={(e) => set("brand", e.target.value)} required />
        </Field>
        <Field label="Model" error={errs.model}>
          <input value={f.model} onChange={(e) => set("model", e.target.value)} required />
        </Field>
        <Field label="Daily rate (₹)" error={errs.rental_rate} hint={vehicle ? "Changing it asks for confirmation" : undefined}>
          <input type="number" min={1} step="1" value={f.rental_rate || ""} onChange={(e) => set("rental_rate", Number(e.target.value))} required />
        </Field>
        <Field label="Seats" error={errs.seating_capacity}>
          <input type="number" min={1} max={60} value={f.seating_capacity} onChange={(e) => set("seating_capacity", Number(e.target.value))} required />
        </Field>
        <Field label="Transmission" error={errs.transmission}>
          <select value={f.transmission} onChange={(e) => set("transmission", e.target.value as VehicleInput["transmission"])}>
            {TRANSMISSIONS.map((t) => <option key={t}>{t}</option>)}
          </select>
        </Field>
        <Field label="Fuel" error={errs.fuel_type}>
          <select value={f.fuel_type} onChange={(e) => set("fuel_type", e.target.value as VehicleInput["fuel_type"])}>
            {FUEL_TYPES.map((t) => <option key={t}>{t}</option>)}
          </select>
        </Field>
        <Field label="Last service" error={errs.last_service_date}>
          <input type="date" value={f.last_service_date ?? ""} onChange={(e) => set("last_service_date", e.target.value || null)} />
        </Field>
        <Field label="Next service due" error={errs.next_service_due}>
          <input type="date" value={f.next_service_due ?? ""} onChange={(e) => set("next_service_due", e.target.value || null)} />
        </Field>
      </form>
    </Modal>
  );
}

// ------------------------------------------------------------ availability
function AvailabilityModal({ vehicle, onClose }: { vehicle: Vehicle; onClose: () => void }) {
  const { today } = useApp();
  const [from, setFrom] = useState(today);
  const [to, setTo] = useState(addDays(today, 3));
  const { data, error, loading } = useAsync(
    () => api.get<{ available: boolean; conflicts: Conflict[] }>(`/vehicles/${vehicle.vehicle_id}/availability`, { from, to }),
    [from, to],
  );
  return (
    <Modal title={`Availability · ${vehicle.brand} ${vehicle.model}`} onClose={onClose}>
      <div className="row gap">
        <Field label="From"><input type="date" value={from} onChange={(e) => setFrom(e.target.value)} /></Field>
        <Field label="To"><input type="date" value={to} min={from} onChange={(e) => setTo(e.target.value)} /></Field>
      </div>
      {error && <div className="alert alert-error">{error}</div>}
      {data && (
        <div className={loading ? "refetching" : ""}>
          {data.available
            ? <div className="alert alert-good"><CircleCheck size={18} /> Free for the whole period.</div>
            : <ConflictList conflicts={data.conflicts} />}
        </div>
      )}
    </Modal>
  );
}

export function ConflictList({ conflicts }: { conflicts: Conflict[] }) {
  return (
    <div className="alert alert-warn">
      <b><TriangleAlert size={16} style={{ verticalAlign: -3 }} /> Not free for those dates.</b> It overlaps with:
      <ul className="conflicts">
        {conflicts.map((c) => (
          <li key={`${c.kind}-${c.id}`}>
            {c.kind === "rental" ? `Rental #${c.id}` : `Maintenance #${c.id}`} · {date(c.from)} → {date(c.to)} · {c.status.replace(/_/g, " ")}
            {c.description && <span className="muted"> — {c.description}</span>}
          </li>
        ))}
      </ul>
    </div>
  );
}
