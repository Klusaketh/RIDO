import { useMemo, useState } from "react";
import { api } from "../api";
import { CircleCheck, Clock, CreditCard, Search, Undo2 } from "lucide-react";
import { Badge, Counter, Empty, ErrorBox, PageHeader, Presence, Skeleton, Stat, useAsync, useDebounced } from "../components/ui";
import { compactMoney, count, dateTime, money } from "../format";
import { PAYMENT_METHODS, type Payment } from "../types";
import { InvoiceModal } from "./Rentals";

export default function Payments() {
  const [method, setMethod] = useState("");
  const [q, setQ] = useState("");
  const dq = useDebounced(q, 150).toLowerCase();
  const { data, error, loading, reload } = useAsync(() => api.get<Payment[]>("/payments", { method }), [method]);
  const [invoiceId, setInvoiceId] = useState<number | null>(null);

  const rows = useMemo(() => (data ?? []).filter((p) =>
    !dq || `${p.rental_id} ${p.customer_name} ${p.vehicle_model} ${p.transaction_ref}`.toLowerCase().includes(dq)), [data, dq]);
  const totals = useMemo(() => {
    const t = { paid: 0, pending: 0, refunded: 0 };
    for (const p of rows) t[p.payment_status] += p.amount;
    return t;
  }, [rows]);

  return (
    <div>
      <PageHeader title="Payments" subtitle="Simulated payments: no real money moves. Record new ones from a rental." />
      <div className="filters">
        <select value={method} onChange={(e) => setMethod(e.target.value)} aria-label="Method">
          <option value="">All methods</option>
          {PAYMENT_METHODS.map((m) => <option key={m}>{m}</option>)}
        </select>
        <div className="searchfield"><Search size={17} aria-hidden /><input type="search" aria-label="Search payments" placeholder="Search rental, customer or reference" value={q} onChange={(e) => setQ(e.target.value)} /></div>
      </div>
      {data && (
        <section className="stats stats-3">
          <Stat i={0} icon={CircleCheck} label="Paid (shown)" value={<Counter value={totals.paid} format={compactMoney} />} sub={`${count(rows.length)} payments`} />
          <Stat i={1} icon={Clock} label="Pending" value={<Counter value={totals.pending} format={compactMoney} />} tone={totals.pending ? "warn" : undefined} sub={totals.pending ? "Awaiting confirmation" : undefined} />
          <Stat i={2} icon={Undo2} label="Refunded" value={<Counter value={totals.refunded} format={compactMoney} />} />
        </section>
      )}
      {error && <ErrorBox message={error} onRetry={reload} />}
      {!data && !error ? <Skeleton kind="table" n={8} /> : data && (
        <div className={`card card-flush ${loading ? "refetching" : ""}`}>
          {rows.length === 0 ? <Empty icon={CreditCard}>No payments found.</Empty> : (
            <div className="table-wrap">
              <table className="table">
                <thead><tr><th>Date</th><th>Reference</th><th>Rental</th><th>Customer</th><th>Method</th><th>Status</th><th className="num">Amount</th></tr></thead>
                <tbody>
                  {rows.map((p) => (
                    <tr key={p.payment_id}>
                      <td className="nowrap">{dateTime(p.payment_date)}</td>
                      <td className="mono small">{p.transaction_ref}</td>
                      <td><button className="link" onClick={() => setInvoiceId(p.rental_id)}>#{p.rental_id}</button>
                        {p.vehicle_model && <span className="muted small"> · {p.vehicle_model}</span>}</td>
                      <td>{p.customer_name}</td>
                      <td>{p.payment_method}</td>
                      <td><Badge value={p.payment_status} /></td>
                      <td className="num">{money(p.amount)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}
      <Presence>{invoiceId != null && <InvoiceModal rentalId={invoiceId} onClose={() => setInvoiceId(null)} />}</Presence>
    </div>
  );
}
