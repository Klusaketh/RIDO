import { AnimatePresence, motion } from "framer-motion";
import { ArrowLeft, ArrowRight, Check, ReceiptText, Search, UserPlus } from "lucide-react";
import { useEffect, useMemo, useRef, useState } from "react";
import { api, ApiError, errorMessage } from "../api";
import { useApp } from "../App";
import { addDays, count, money, money2 } from "../format";
import { CustomerForm } from "../pages/Customers";
import { InvoiceModal } from "../pages/Rentals";
import { ConflictList } from "../pages/Vehicles";
import type { Calculation, Conflict, Customer, Rental } from "../types";
import { Badge, Busy, Counter, EASE, Empty, Field, Modal, Presence, Route, Skeleton, useAsync } from "./ui";
import { fixEnd, Specs, type CardVehicle, VehiclePhoto } from "./vehicles";

export interface BookingPrefill { vehicle_id?: number; customer_id?: number | null; rental_date?: string; return_date?: string }
type Option = CardVehicle & { plate_number?: string; estimate?: Calculation | null };

/**
 * One booking flow for staff and customers: trip → (customer) → confirm → success.
 * Availability and every price come from the API; the success screen appears only after the API answered 201.
 */
export function BookingDrawer({ prefill, portal = false, onClose, onBooked }: {
  prefill?: BookingPrefill; portal?: boolean; onClose: () => void;
  /** Called once, when the server has saved the booking (the drawer stays open on the success screen). */
  onBooked?: (r: Rental) => void;
}) {
  const { today, name } = useApp();
  const steps = portal ? ["Your trip", "Confirm"] : ["Trip", "Customer", "Confirm"];
  const [step, setStep] = useState(0);
  const [start, setStart] = useState(prefill?.rental_date ?? today);
  const [end, setEnd] = useState(prefill?.return_date ?? addDays(prefill?.rental_date ?? today, 1));
  const [vehicleId, setVehicleId] = useState<number | null>(prefill?.vehicle_id ?? null);
  const [customerId, setCustomerId] = useState<number | null>(prefill?.customer_id ?? null);
  const [vq, setVq] = useState("");
  const [cq, setCq] = useState("");
  const [adding, setAdding] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [done, setDone] = useState<Rental | null>(null);
  const [invoice, setInvoice] = useState(false);
  const pane = useRef<HTMLDivElement>(null);

  const datesOk = !!start && !!end && end >= start && start >= today;
  const free = useAsync(
    () => (datesOk ? api.get<Option[]>(portal ? "/portal/vehicles" : "/vehicles", { from: start, to: end }) : Promise.resolve([] as Option[])),
    [start, end, portal]);
  const customers = useAsync(() => (portal ? Promise.resolve([] as Customer[]) : api.get<Customer[]>("/customers")), [portal]);
  const vehicle = free.data?.find((v) => v.vehicle_id === vehicleId) ?? null;
  const blocked = !!vehicleId && !!free.data && !free.loading && !vehicle;
  // Staff also see what is in the way; customers never see other people's bookings.
  const clash = useAsync(
    () => (blocked && !portal && datesOk
      ? api.get<{ conflicts: Conflict[] }>(`/vehicles/${vehicleId}/availability`, { from: start, to: end }).then((r) => r.conflicts)
      : Promise.resolve([] as Conflict[])),
    [blocked, portal, vehicleId, start, end]);
  const customer = customers.data?.find((c) => c.customer_id === customerId) ?? null;
  const est = vehicle?.estimate ?? null;
  const last = step === steps.length - 1;
  const onCustomer = !portal && step === 1;
  const ready = !!vehicle && !!est && datesOk && !free.loading && (!onCustomer || !!customerId);

  const vList = useMemo(() => {
    const q = vq.toLowerCase();
    return (free.data ?? []).filter((v) => `${v.brand} ${v.model} ${v.type} ${v.plate_number ?? ""}`.toLowerCase().includes(q));
  }, [free.data, vq]);
  const cList = useMemo(() => {
    const q = cq.toLowerCase();
    return (customers.data ?? []).filter((c) => `${c.name} ${c.email} ${c.phone}`.toLowerCase().includes(q));
  }, [customers.data, cq]);

  useEffect(() => { pane.current?.focus({ preventScroll: true }); }, [step, done]);
  const go = (n: number) => { setError(null); setStep(n); };

  const submit = async () => {
    if (!vehicle || busy) return;
    setBusy(true);
    setError(null);
    try {
      const body = { vehicle_id: vehicle.vehicle_id, rental_date: start, return_date: end };
      const out = await api.post<{ rental: Rental }>(portal ? "/portal/rentals" : "/rentals", portal ? body : { ...body, customer_id: customerId });
      setDone(out.rental);
      onBooked?.(out.rental);
    } catch (e) {
      setError(errorMessage(e));
      if (e instanceof ApiError && e.status === 409) { setStep(0); free.reload(); }
    } finally {
      setBusy(false);
    }
  };

  const price = est && (
    <div className={`price-box ${free.loading ? "refetching" : ""}`}>
      <dl className="kv">
        <dt>{money2(est.daily_rate)} × {est.days} day{est.days === 1 ? "" : "s"}</dt><dd>{money2(est.total_amount)}</dd>
        <dt>Security deposit</dt><dd>None</dd>
        <dt>Late return</dt><dd>{est.late_fee_per_day != null ? `${money(est.late_fee_per_day)} per extra day` : "Charged per extra day"}</dd>
      </dl>
      <div className="price-total"><span>Total</span><b><Counter value={est.total_amount} format={money} /></b></div>
    </div>
  );

  if (done) {
    return (
      <Modal drawer title="Booking saved" onClose={onClose}
        footer={<>
          <button type="button" className="btn" onClick={() => setInvoice(true)}><ReceiptText size={16} /> View invoice</button>
          <button type="button" className="btn btn-primary" onClick={onClose}>Done</button>
        </>}>
        <div className="success" ref={pane} tabIndex={-1} role="status">
          <svg className="success-ring" viewBox="0 0 104 104" fill="none" aria-hidden>
            <motion.circle cx="52" cy="52" r="47" stroke="var(--good)" strokeWidth="6" strokeLinecap="round"
              initial={{ pathLength: 0 }} animate={{ pathLength: 1 }} transition={{ duration: 0.6, ease: EASE }} />
            <motion.path d="m32 53 14 14 27-29" stroke="var(--good)" strokeWidth="8" strokeLinecap="round" strokeLinejoin="round"
              initial={{ pathLength: 0, opacity: 0 }} animate={{ pathLength: 1, opacity: 1 }} transition={{ duration: 0.35, delay: 0.45, ease: EASE }} />
          </svg>
          <h2>{portal ? "You're booked" : "Booking confirmed"}</h2>
          <p className="muted">Booking #{done.rental_id} · {done.vehicle_brand} {done.vehicle_model}{!portal && ` for ${done.customer_name}`}</p>
          <div><Badge value={done.status} /></div>
          <div className="price-box">
            <Route from={done.rental_date} to={done.return_date} label={money(done.total_amount)} />
          </div>
          <p className="muted small">{done.status === "ongoing" ? "The rental started today, so the vehicle is now marked as rented."
            : portal ? "Bring your driving licence. You pay at the rental desk when you collect the vehicle." : "Press Start in Rentals when you hand over the keys."}</p>
        </div>
        <Presence>{invoice && <InvoiceModal rentalId={done.rental_id} base={portal ? "/portal/rentals" : "/rentals"} onClose={() => setInvoice(false)} />}</Presence>
      </Modal>
    );
  }

  return (
    <Modal drawer title={portal ? "Book your ride" : "New booking"} onClose={onClose}
      footer={<>
        {step > 0 && <button type="button" className="btn" onClick={() => go(step - 1)} disabled={busy}><ArrowLeft size={16} /> Back</button>}
        <div className="spacer" />
        {last
          ? <button type="button" className="btn btn-primary" onClick={submit} disabled={!ready || busy}>
              <Busy on={busy} label="Booking…"><Check size={17} /> Confirm booking{est && ` · ${money(est.total_amount)}`}</Busy></button>
          : <button type="button" className="btn btn-primary" onClick={() => go(step + 1)} disabled={!ready}>Continue <ArrowRight size={16} /></button>}
      </>}>
      <ol className="steps" aria-label="Booking steps">
        {steps.map((s, i) => <li key={s} className={i < step ? "done" : i === step ? "now" : ""} aria-current={i === step ? "step" : undefined}>{s}</li>)}
      </ol>
      {error && <div className="alert alert-error" role="alert">{error}</div>}

      <AnimatePresence mode="wait" initial={false}>
        <motion.div key={step} ref={pane} tabIndex={-1} className="bk-step" initial={{ opacity: 0, x: 24 }} animate={{ opacity: 1, x: 0 }}
          exit={{ opacity: 0, x: -24 }} transition={{ duration: 0.2, ease: EASE }}>
          {step === 0 && <>
            {vehicle && <>
              <VehiclePhoto className="bk-photo" name={`${vehicle.brand} ${vehicle.model}`} type={vehicle.type} eager />
              <div className="bk-title">
                <div><h3 className="vcard-name"><small>{vehicle.brand} · {vehicle.type}</small>{vehicle.model}</h3></div>
                <button type="button" className="btn btn-sm" onClick={() => setVehicleId(null)}>Change</button>
              </div>
              <Specs v={vehicle} />
            </>}
            <div className="bk-dates">
              <Field label="Pick-up date"><input type="date" value={start} min={today} onChange={(e) => { setStart(e.target.value); setEnd(fixEnd(e.target.value, end)); }} required /></Field>
              <Field label="Return date"><input type="date" value={end} min={start} max={start ? addDays(start, 90) : undefined} onChange={(e) => setEnd(e.target.value)} required /></Field>
            </div>
            {blocked && (portal
              ? <div className="alert alert-warn">This vehicle isn't free for those dates. Try other dates or pick another one below.</div>
              : clash.data?.length ? <ConflictList conflicts={clash.data} /> : <div className="alert alert-warn">Not free for those dates.</div>)}
            {!vehicle && <>
              <div className="searchfield" style={{ maxWidth: "none", flex: "none" }}><Search size={17} aria-hidden />
                <input type="search" placeholder="Search free vehicles" aria-label="Search free vehicles" value={vq} onChange={(e) => setVq(e.target.value)} /></div>
              {free.error && <div className="alert alert-error">{free.error}</div>}
              {!free.data ? <Skeleton kind="card" n={5} /> : vList.length === 0 ? <Empty>No vehicle is free for this search and these dates.</Empty> : (
                <div className={`picklist ${free.loading ? "refetching" : ""}`} role="radiogroup" aria-label="Free vehicles">
                  {vList.map((v) => (
                    <label key={v.vehicle_id} className="pick">
                      <input type="radio" name="vehicle" checked={false} onChange={() => setVehicleId(v.vehicle_id)} />
                      <VehiclePhoto className="vthumb" name={`${v.brand} ${v.model}`} type={v.type} />
                      <div className="pick-main"><div><b>{v.brand} {v.model}</b></div><div className="muted small">{v.type} · {v.seating_capacity} seats · {v.transmission}</div></div>
                      <div className="vprice"><b style={{ fontSize: 15 }}>{money(v.rental_rate)}</b></div>
                    </label>
                  ))}
                </div>
              )}
            </>}
            {price}
          </>}

          {onCustomer && <>
            <div className="row gap-sm">
              <div className="searchfield" style={{ maxWidth: "none" }}><Search size={17} aria-hidden />
                <input type="search" placeholder="Search customers" aria-label="Search customers" value={cq} onChange={(e) => setCq(e.target.value)} /></div>
              <button type="button" className="btn" onClick={() => setAdding(true)}><UserPlus size={16} /> New</button>
            </div>
            {customers.error && <div className="alert alert-error">{customers.error}</div>}
            {!customers.data ? <Skeleton kind="card" n={6} /> : cList.length === 0
              ? <Empty icon={UserPlus} action={<button type="button" className="btn" onClick={() => setAdding(true)}>Register a customer</button>}>Nobody matches “{cq}”.</Empty> : (
              <div className="picklist" style={{ maxHeight: "none" }} role="radiogroup" aria-label="Customer">
                {cList.map((c) => (
                  <label key={c.customer_id} className="pick">
                    <input type="radio" name="customer" checked={customerId === c.customer_id} onChange={() => setCustomerId(c.customer_id)} />
                    <span className="avatar" aria-hidden>{c.name[0]}</span>
                    <div className="pick-main"><div><b>{c.name}</b></div><div className="muted small">{c.phone} · {c.email}</div></div>
                    <span className="muted small">{count(c.total_rentals ?? 0)} rentals</span>
                  </label>
                ))}
              </div>
            )}
          </>}

          {last && vehicle && <>
            <div className="vcell">
              <VehiclePhoto className="vthumb" name={`${vehicle.brand} ${vehicle.model}`} type={vehicle.type} />
              <div><b>{vehicle.brand} {vehicle.model}</b><div className="muted small">{vehicle.type} · {vehicle.seating_capacity} seats · {vehicle.transmission}</div></div>
            </div>
            <Route from={start} to={end} label={est && `${est.days} day${est.days === 1 ? "" : "s"}`} />
            <div className="vcell"><span className="avatar" aria-hidden>{(portal ? name : customer?.name)?.[0]}</span>
              <div><b>{portal ? name : customer?.name}</b><div className="muted small">{portal ? "Bring your driving licence" : customer?.phone}</div></div></div>
            {price}
            <p className="muted small">{!portal && start <= today ? "Starts today, so the rental begins as soon as you confirm."
              : portal ? "Staff hand over the keys on your pick-up date. You can cancel free of charge until then."
                : "Saved as reserved until you hand over the keys."} Payments are simulated in this demo.</p>
          </>}
        </motion.div>
      </AnimatePresence>

      <Presence>
        {adding && <CustomerForm key="new-customer" customer={null} onClose={() => setAdding(false)}
          onSaved={(c) => { setAdding(false); customers.setData([c, ...(customers.data ?? [])]); setCustomerId(c.customer_id); setCq(""); }} />}
      </Presence>
    </Modal>
  );
}
