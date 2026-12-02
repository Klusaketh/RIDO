import { KeyRound, Plus, Printer, Search } from "lucide-react";
import { FormEvent, useEffect, useMemo, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { api, errorMessage } from "../api";
import { useApp } from "../App";
import {
  Badge, Busy, Empty, ErrorBox, Field, Logo, Modal, PageHeader, Presence, Route, Skeleton, Tabs, useAsync, useConfirm, useDebounced, useToast,
} from "../components/ui";
import { BookingDrawer } from "../components/booking";
import { VehicleCell } from "../components/vehicles";
import { date, dateTime, money, money2 } from "../format";
import {
  PAYMENT_METHODS, type Invoice, type PaymentMethod, type Rental, type RentalStatus, type ReturnResult,
} from "../types";

type Filter = "all" | RentalStatus | "overdue";

export default function Rentals() {
  const { today } = useApp();
  const [params, setParams] = useSearchParams();
  const [filter, setFilter] = useState<Filter>("all");
  const [q, setQ] = useState("");
  const dq = useDebounced(q, 150).toLowerCase();
  const apiStatus = filter === "all" || filter === "overdue" ? undefined : filter;
  const { data, error, loading, reload } = useAsync(
    () => api.get<Rental[]>("/rentals", { status: filter === "overdue" ? "ongoing" : apiStatus, limit: 500 }),
    [filter],
  );
  const [booking, setBooking] = useState(params.get("new") === "1");
  const [returning, setReturning] = useState<Rental | null>(null);
  const [paying, setPaying] = useState<Rental | null>(null);
  const [invoiceId, setInvoiceId] = useState<number | null>(null);
  const confirm = useConfirm();
  const toast = useToast();

  useEffect(() => {
    if (params.get("new") === "1") {
      setBooking(true);
      params.delete("new");
      setParams(params, { replace: true });
    }
  }, [params, setParams]);

  const rows = useMemo(() => {
    let r = data ?? [];
    if (filter === "overdue") r = r.filter((x) => x.is_overdue);
    if (dq) r = r.filter((x) => `${x.rental_id} ${x.customer_name} ${x.vehicle_brand} ${x.vehicle_model} ${x.plate_number}`.toLowerCase().includes(dq));
    return r;
  }, [data, filter, dq]);

  const act = async (r: Rental, kind: "start" | "cancel") => {
    const ok = await confirm(kind === "start"
      ? { title: "Start rental", message: <>Hand over <b>{r.vehicle_brand} {r.vehicle_model}</b> to <b>{r.customer_name}</b> now?</>, confirmLabel: "Start rental" }
      : { title: "Cancel booking", danger: true, confirmLabel: "Cancel booking",
          message: <>Cancel rental #{r.rental_id} for <b>{r.customer_name}</b>? Any payments on it will be marked refunded.</> });
    if (!ok) return;
    try {
      if (kind === "start") {
        await api.post(`/rentals/${r.rental_id}/start`);
        toast("success", `Rental #${r.rental_id} started`);
      } else {
        const out = await api.post<{ payments_refunded: number }>(`/rentals/${r.rental_id}/cancel`);
        toast("success", `Booking cancelled${out.payments_refunded ? ` · ${out.payments_refunded} payment(s) refunded` : ""}`);
      }
      reload();
    } catch (e) {
      toast("error", errorMessage(e));
    }
  };

  return (
    <div>
      <PageHeader title="Rentals" subtitle="Hand over keys, take returns and collect payments."
        actions={<button className="btn btn-primary" onClick={() => setBooking(true)}><Plus size={17} /> New booking</button>} />
      <div className="filters">
        <Tabs value={filter} onChange={setFilter} options={[
          { value: "all", label: "All" }, { value: "reserved", label: "Reserved" }, { value: "ongoing", label: "Ongoing" },
          { value: "overdue", label: "Overdue" }, { value: "completed", label: "Completed" }, { value: "cancelled", label: "Cancelled" },
        ]} />
        <div className="searchfield"><Search size={17} aria-hidden /><input type="search" aria-label="Search rentals" placeholder="Search number, customer or plate" value={q} onChange={(e) => setQ(e.target.value)} /></div>
      </div>

      {error && <ErrorBox message={error} onRetry={reload} />}
      {!data && !error ? <Skeleton kind="table" n={8} /> : data && (
        <div className={`card card-flush ${loading ? "refetching" : ""}`}>
          {rows.length === 0 ? <Empty icon={KeyRound} action={<button className="btn" onClick={() => setBooking(true)}>New booking</button>}>No rentals here.</Empty> : (
            <div className="table-wrap">
              <table className="table table-cards">
                <thead>
                  <tr><th>Vehicle</th><th>Customer</th><th>Trip</th><th>Status</th><th className="num">Amount</th><th /></tr>
                </thead>
                <tbody>
                  {rows.map((r) => (
                    <tr key={r.rental_id}>
                      <td><VehicleCell name={`${r.vehicle_brand} ${r.vehicle_model}`} type={r.vehicle_type} sub={<>#{r.rental_id} · <span className="mono">{r.plate_number}</span></>} /></td>
                      <td>{r.customer_name}</td>
                      <td className="nowrap">
                        <Route small from={r.rental_date} to={r.return_date} />
                        {r.actual_return_date && <div className="muted small">Returned {date(r.actual_return_date)}</div>}
                      </td>
                      <td>
                        <Badge value={r.status} />
                        {r.is_overdue && <> <Badge tone="bad">Overdue</Badge></>}
                        {r.damage_reported && <> <Badge tone="bad">Damage</Badge></>}
                      </td>
                      <td className="num"><b>{money(r.total_amount + r.late_fee)}</b>
                        <div className={`small ${r.balance_due > 0 && r.status !== "cancelled" ? "tone-warn" : "muted"}`}>
                          {r.status === "cancelled" ? "Cancelled" : r.balance_due > 0 ? `${money(r.balance_due)} due` : "Paid"}{r.late_fee > 0 && `, incl. ${money(r.late_fee)} late fee`}
                        </div></td>
                      <td className="row-actions">
                        {r.status === "reserved" && r.rental_date <= today && <button className="btn btn-sm" onClick={() => act(r, "start")}>Start</button>}
                        {r.status === "ongoing" && <button className="btn btn-sm btn-primary" onClick={() => setReturning(r)}>Return</button>}
                        {r.status !== "cancelled" && r.balance_due > 0 && <button className="btn btn-sm" onClick={() => setPaying(r)}>Pay</button>}
                        <button className="btn btn-sm" onClick={() => setInvoiceId(r.rental_id)}>Invoice</button>
                        {r.status === "reserved" && <button className="btn btn-sm btn-ghost-danger" onClick={() => act(r, "cancel")}>Cancel</button>}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}

      <Presence>
      {booking && <BookingDrawer key="book" onClose={() => setBooking(false)} onBooked={reload} />}
      {returning && <ReturnModal key="return" rental={returning} onClose={() => setReturning(null)} onDone={() => { setReturning(null); reload(); }} />}
      {paying && <PaymentModal key="pay" rental={paying} onClose={() => setPaying(null)} onDone={() => { setPaying(null); reload(); }} />}
      {invoiceId != null && <InvoiceModal key="invoice" rentalId={invoiceId} onClose={() => setInvoiceId(null)} />}
      </Presence>
    </div>
  );
}

// ----------------------------------------------------------------- return
function ReturnModal({ rental, onClose, onDone }: { rental: Rental; onClose: () => void; onDone: () => void }) {
  const { today } = useApp();
  const [actual, setActual] = useState(today);
  const [damage, setDamage] = useState(false);
  const [notes, setNotes] = useState("");
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const [result, setResult] = useState<ReturnResult | null>(null);

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    setBusy(true);
    setErr(null);
    try {
      setResult(await api.post<ReturnResult>(`/rentals/${rental.rental_id}/return`, {
        actual_return_date: actual, damage_reported: damage, damage_notes: damage ? notes || null : null,
      }));
    } catch (e2) {
      setErr(errorMessage(e2));
    } finally {
      setBusy(false);
    }
  };

  if (result) {
    const r = result.rental;
    return (
      <Modal title={`Rental #${r.rental_id} returned`} onClose={onDone}
        footer={<button className="btn btn-primary" onClick={onDone}>Done</button>}>
        <dl className="kv">
          <dt>Days late</dt><dd>{result.days_late}</dd>
          <dt>Late fee</dt><dd className={result.late_fee > 0 ? "tone-warn" : ""}>{money(result.late_fee)}</dd>
          <dt>Total due</dt><dd>{money(r.total_amount + r.late_fee)}</dd>
          <dt>Paid so far</dt><dd>{money(r.amount_paid)}</dd>
          <dt>Balance</dt><dd><b>{money(r.balance_due)}</b></dd>
          <dt>Vehicle now</dt><dd><Badge value={result.vehicle_status} /></dd>
        </dl>
        {result.damage_maintenance_id && (
          <div className="alert alert-warn">Damage logged as maintenance job #{result.damage_maintenance_id}.</div>
        )}
      </Modal>
    );
  }

  return (
    <Modal title={`Return · ${rental.vehicle_brand} ${rental.vehicle_model}`} onClose={onClose}
      footer={<>
        <button className="btn" type="button" onClick={onClose}>Cancel</button>
        <button className="btn btn-primary" form="return-form" disabled={busy}><Busy on={busy} label="Saving…">Complete return</Busy></button>
      </>}>
      <form id="return-form" onSubmit={submit} className="stack">
        <p className="muted">{rental.customer_name} · due back {date(rental.return_date)}</p>
        {err && <div className="alert alert-error">{err}</div>}
        <Field label="Actual return date" hint={actual > rental.return_date ? "After the due date — a late fee will be charged." : undefined}>
          <input type="date" value={actual} min={rental.rental_date} max={today} onChange={(e) => setActual(e.target.value)} required />
        </Field>
        <label className="check">
          <input type="checkbox" checked={damage} onChange={(e) => setDamage(e.target.checked)} /> Damage reported
        </label>
        {damage && (
          <Field label="Damage notes" hint="A damage maintenance job is created automatically.">
            <textarea rows={3} maxLength={500} value={notes} onChange={(e) => setNotes(e.target.value)} />
          </Field>
        )}
      </form>
    </Modal>
  );
}

// ---------------------------------------------------------------- payment
export function PaymentModal({ rental, onClose, onDone }: { rental: Rental; onClose: () => void; onDone: () => void }) {
  const [amount, setAmount] = useState(rental.balance_due);
  const [method, setMethod] = useState<PaymentMethod>("UPI");
  const [status, setStatus] = useState<"paid" | "pending">("paid");
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const toast = useToast();

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    setBusy(true);
    setErr(null);
    try {
      const p = await api.post<{ transaction_ref: string }>("/payments", { rental_id: rental.rental_id, amount, payment_method: method, payment_status: status });
      toast("success", `Payment recorded · ${p.transaction_ref}`);
      onDone();
    } catch (e2) {
      setErr(errorMessage(e2));
    } finally {
      setBusy(false);
    }
  };

  return (
    <Modal title={`Record payment · rental #${rental.rental_id}`} onClose={onClose}
      footer={<>
        <button className="btn" type="button" onClick={onClose}>Cancel</button>
        <button className="btn btn-primary" form="pay-form" disabled={busy || amount <= 0}><Busy on={busy} label="Saving…">Record {money(amount)}</Busy></button>
      </>}>
      <form id="pay-form" onSubmit={submit} className="stack">
        <div className="alert alert-info">Payments are <b>simulated</b> — no real gateway is contacted.</div>
        <p className="muted">{rental.customer_name} · balance due <b>{money(rental.balance_due)}</b></p>
        {err && <div className="alert alert-error">{err}</div>}
        <Field label="Amount (₹)">
          <input type="number" min={1} max={rental.balance_due} step="0.01" value={amount || ""} onChange={(e) => setAmount(Number(e.target.value))} required />
        </Field>
        <Field label="Method">
          <div className="seg">
            {PAYMENT_METHODS.map((m) => (
              <button type="button" key={m} className={`seg-btn ${method === m ? "seg-on" : ""}`} onClick={() => setMethod(m)}>{m}</button>
            ))}
          </div>
        </Field>
        <Field label="Status">
          <select value={status} onChange={(e) => setStatus(e.target.value as "paid" | "pending")}>
            <option value="paid">Paid</option>
            <option value="pending">Pending</option>
          </select>
        </Field>
      </form>
    </Modal>
  );
}

// ---------------------------------------------------------------- invoice
export function InvoiceModal({ rentalId, onClose, base = "/rentals" }: { rentalId: number; onClose: () => void; base?: string }) {
  const { data, error } = useAsync(() => api.get<Invoice>(`${base}/${rentalId}/invoice`), [base, rentalId]);
  return (
    <Modal title="Invoice" onClose={onClose} wide
      footer={<>
        <button className="btn" onClick={onClose}>Close</button>
        <button className="btn btn-primary" onClick={() => window.print()} disabled={!data}><Printer size={16} /> Print / save PDF</button>
      </>}>
      {error && <div className="alert alert-error">{error}</div>}
      {!data && !error ? <Skeleton kind="card" n={8} /> : data && (
        <div className="invoice print-area">
          <div className="invoice-head">
            <div>
              <div className="brand" style={{ padding: 0 }}><Logo /><div><div className="brand-name">RIDO</div><div className="brand-sub">Vehicle Rentals</div></div></div>
            </div>
            <div className="right">
              <div className="invoice-no">{data.invoice_number}</div>
              <div className="muted small">Issued {date(data.issued_on)}</div>
              <Badge value={data.status} />
            </div>
          </div>
          <div className="invoice-parties">
            <div>
              <div className="muted small">Billed to</div>
              <b>{data.customer.name}</b>
              <div>{data.customer.email}</div>
              <div>{data.customer.phone}</div>
              {data.customer.address && <div>{data.customer.address}</div>}
            </div>
            <div>
              <div className="muted small">Vehicle</div>
              <b>{data.vehicle.brand} {data.vehicle.model}</b>
              <div className="mono">{data.vehicle.plate_number}</div>
              <div>{data.vehicle.type}</div>
              <div className="muted small mt">Rental #{data.rental.rental_id} · {data.rental.days} day(s)</div>
              <div>{date(data.rental.rental_date)} → {date(data.rental.return_date)}</div>
              {data.rental.actual_return_date && <div className="muted small">Returned {date(data.rental.actual_return_date)}</div>}
            </div>
          </div>
          <table className="table">
            <thead><tr><th>Description</th><th className="num">Qty</th><th className="num">Unit price</th><th className="num">Amount</th></tr></thead>
            <tbody>
              {data.line_items.map((li, i) => (
                <tr key={i}>
                  <td>{li.description}</td>
                  <td className="num">{li.quantity} {li.unit}{li.quantity === 1 ? "" : "s"}</td>
                  <td className="num">{money2(li.unit_price)}</td>
                  <td className="num">{money2(li.amount)}</td>
                </tr>
              ))}
            </tbody>
            <tfoot>
              <tr><td colSpan={3} className="num">Total</td><td className="num"><b>{money2(data.total)}</b></td></tr>
              <tr><td colSpan={3} className="num">Paid</td><td className="num">{money2(data.amount_paid)}</td></tr>
              <tr><td colSpan={3} className="num">Balance due</td><td className="num"><b>{money2(data.balance_due)}</b></td></tr>
            </tfoot>
          </table>
          {data.payments.length > 0 && (
            <>
              <h4>Payments</h4>
              <table className="table table-compact">
                <thead><tr><th>Date</th><th>Method</th><th>Reference</th><th>Status</th><th className="num">Amount</th></tr></thead>
                <tbody>
                  {data.payments.map((p) => (
                    <tr key={p.payment_id}>
                      <td>{dateTime(p.date)}</td><td>{p.method}</td><td className="mono small">{p.transaction_ref}</td>
                      <td><Badge value={p.status} /></td><td className="num">{money2(p.amount)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </>
          )}
          <p className="muted small">{data.note}</p>
        </div>
      )}
    </Modal>
  );
}
