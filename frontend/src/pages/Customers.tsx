import { FormEvent, useState } from "react";
import { api, errorMessage, fieldErrors } from "../api";
import { Badge, Busy, Empty, ErrorBox, Field, Modal, PageHeader, Presence, Route, Skeleton, useAsync, useConfirm, useDebounced, useToast } from "../components/ui";
import { VehicleCell } from "../components/vehicles";
import { Plus, Search, Users } from "lucide-react";
import { count, date, money } from "../format";
import type { Customer, CustomerInput, Rental } from "../types";

export default function Customers() {
  const [q, setQ] = useState("");
  const dq = useDebounced(q);
  const { data, error, loading, reload } = useAsync(() => api.get<Customer[]>("/customers", { q: dq }), [dq]);
  const [editing, setEditing] = useState<Customer | "new" | null>(null);
  const [history, setHistory] = useState<Customer | null>(null);
  const [access, setAccess] = useState<Customer | null>(null);
  const confirm = useConfirm();
  const toast = useToast();

  const remove = async (c: Customer) => {
    const ok = await confirm({
      title: "Delete customer", danger: true, confirmLabel: "Delete",
      message: <>Delete <b>{c.name}</b>? Customers with rental history are kept for invoices and can't be deleted.</>,
    });
    if (!ok) return;
    try {
      await api.del(`/customers/${c.customer_id}`);
      toast("success", "Customer deleted");
      reload();
    } catch (e) {
      toast("error", errorMessage(e));
    }
  };

  return (
    <div>
      <PageHeader title="Customers" subtitle={data ? `${data.length} customer${data.length === 1 ? "" : "s"}` : undefined}
        actions={<button className="btn btn-primary" onClick={() => setEditing("new")}><Plus size={17} /> Add customer</button>} />
      <div className="filters">
        <div className="searchfield"><Search size={17} aria-hidden /><input type="search" aria-label="Search customers" placeholder="Search name, email or phone" value={q} onChange={(e) => setQ(e.target.value)} /></div>
      </div>
      {error && <ErrorBox message={error} onRetry={reload} />}
      {!data && !error ? <Skeleton kind="table" n={8} /> : data && (
        <div className={`card card-flush ${loading ? "refetching" : ""}`}>
          {data.length === 0 ? <Empty icon={Users}>No customers found.</Empty> : (
            <div className="table-wrap">
              <table className="table">
                <thead>
                  <tr><th>Name</th><th>Contact</th><th>Driving licence</th><th className="num">Rentals</th><th className="num">Total spent</th><th>Since</th><th /></tr>
                </thead>
                <tbody>
                  {data.map((c) => (
                    <tr key={c.customer_id}>
                      <td><div className="vcell"><span className="avatar" aria-hidden>{c.name[0]}</span><div><b>{c.name}</b>{c.address && <div className="muted small">{c.address}</div>}</div></div></td>
                      <td>{c.email}<div className="muted small">{c.phone}</div></td>
                      <td className="mono">{c.driver_license}</td>
                      <td className="num">{count(c.total_rentals ?? 0)}</td>
                      <td className="num">{money(c.total_spent ?? 0)}</td>
                      <td className="nowrap">{date(c.created_at)}</td>
                      <td className="row-actions">
                        <button className="btn btn-sm" onClick={() => setHistory(c)}>History</button>
                        <button className="btn btn-sm" onClick={() => setAccess(c)}>Login</button>
                        <button className="btn btn-sm" onClick={() => setEditing(c)}>Edit</button>
                        <button className="btn btn-sm btn-ghost-danger" onClick={() => remove(c)}>Delete</button>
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
      {editing && <CustomerForm key="form" customer={editing === "new" ? null : editing} onClose={() => setEditing(null)}
        onSaved={() => { setEditing(null); reload(); }} />}
      {history && <HistoryModal key="history" customer={history} onClose={() => setHistory(null)} />}
      {access && <PortalAccessModal key="access" customer={access} onClose={() => setAccess(null)} />}
      </Presence>
    </div>
  );
}

/** Staff give an existing customer a portal login, or reset a forgotten password. */
function PortalAccessModal({ customer, onClose }: { customer: Customer; onClose: () => void }) {
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const toast = useToast();
  const submit = async (e: FormEvent) => {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      await api.post(`/customers/${customer.customer_id}/portal-access`, { password });
      toast("success", `${customer.name} can now sign in with ${customer.email}`);
      onClose();
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  };
  return (
    <Modal title={`Customer login for ${customer.name}`} onClose={onClose}
      footer={<>
        <button className="btn" type="button" onClick={onClose}>Cancel</button>
        <button className="btn btn-primary" form="access-form" disabled={busy}><Busy on={busy} label="Saving…">Set password</Busy></button>
      </>}>
      <form id="access-form" onSubmit={submit}>
        {error && <div className="alert alert-error">{error}</div>}
        <p>They sign in with <b>{customer.email}</b>. This replaces any password they already have.</p>
        <Field label="New password" hint="At least 8 characters">
          <input type="password" value={password} onChange={(e) => setPassword(e.target.value)} autoComplete="new-password" required minLength={8} maxLength={72} autoFocus />
        </Field>
      </form>
    </Modal>
  );
}

const EMPTY: CustomerInput = { name: "", email: "", phone: "+91 ", driver_license: "", address: "" };

export function CustomerForm({ customer, onClose, onSaved }: {
  customer: Customer | null; onClose: () => void; onSaved: (c: Customer) => void;
}) {
  const [f, setF] = useState<CustomerInput>(customer
    ? { name: customer.name, email: customer.email, phone: customer.phone, driver_license: customer.driver_license, address: customer.address ?? "" }
    : EMPTY);
  const [errs, setErrs] = useState<Record<string, string>>({});
  const [formError, setFormError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const toast = useToast();
  const set = (k: keyof CustomerInput, v: string) => setF((p) => ({ ...p, [k]: v }));

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    setBusy(true);
    setErrs({});
    setFormError(null);
    const body = { ...f, address: f.address?.trim() || null };
    try {
      let saved: Customer;
      if (customer) {
        const changed = Object.fromEntries(Object.entries(body).filter(([k, v]) => (customer as unknown as Record<string, unknown>)[k] !== v));
        saved = Object.keys(changed).length ? await api.patch<Customer>(`/customers/${customer.customer_id}`, changed) : customer;
      } else {
        saved = await api.post<Customer>("/customers", body);
      }
      toast("success", customer ? "Customer updated" : "Customer added");
      onSaved(saved);
    } catch (err) {
      const fe = fieldErrors(err);
      setErrs(fe);
      if (!Object.keys(fe).length) setFormError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  return (
    <Modal title={customer ? `Edit ${customer.name}` : "Add customer"} onClose={onClose}
      footer={<>
        <button className="btn" type="button" onClick={onClose}>Cancel</button>
        <button className="btn btn-primary" form="customer-form" disabled={busy}><Busy on={busy} label="Saving…">Save</Busy></button>
      </>}>
      <form id="customer-form" className="form-grid" onSubmit={submit}>
        {formError && <div className="alert alert-error field-span">{formError}</div>}
        <Field label="Full name" error={errs.name} span>
          <input value={f.name} onChange={(e) => set("name", e.target.value)} required minLength={2} />
        </Field>
        <Field label="Email" error={errs.email}>
          <input type="email" value={f.email} onChange={(e) => set("email", e.target.value)} required />
        </Field>
        <Field label="Phone" error={errs.phone} hint="+91 98765 43210">
          <input value={f.phone} onChange={(e) => set("phone", e.target.value)} required />
        </Field>
        <Field label="Driving licence no." error={errs.driver_license} span>
          <input value={f.driver_license} onChange={(e) => set("driver_license", e.target.value.toUpperCase())} required minLength={6} />
        </Field>
        <Field label="Address" error={errs.address} span>
          <textarea rows={2} value={f.address ?? ""} onChange={(e) => set("address", e.target.value)} />
        </Field>
      </form>
    </Modal>
  );
}

function HistoryModal({ customer, onClose }: { customer: Customer; onClose: () => void }) {
  const { data, error } = useAsync(() => api.get<Rental[]>(`/customers/${customer.customer_id}/rentals`), [customer.customer_id]);
  return (
    <Modal title={`Rental history · ${customer.name}`} onClose={onClose} wide>
      {error && <div className="alert alert-error">{error}</div>}
      {!data && !error ? <Skeleton kind="table" n={8} /> : data && (data.length === 0 ? <Empty icon={Users}>No rentals yet.</Empty> : (
        <div className="table-wrap">
          <table className="table">
            <thead><tr><th>#</th><th>Vehicle</th><th>Dates</th><th>Status</th><th className="num">Total</th><th className="num">Balance</th></tr></thead>
            <tbody>
              {data.map((r) => (
                <tr key={r.rental_id}>
                  <td className="muted">{r.rental_id}</td>
                  <td><VehicleCell name={`${r.vehicle_brand} ${r.vehicle_model}`} type={r.vehicle_type} sub={r.plate_number} /></td>
                  <td className="nowrap"><Route small from={r.rental_date} to={r.return_date} /></td>
                  <td><Badge value={r.status} /></td>
                  <td className="num">{money(r.total_amount + r.late_fee)}</td>
                  <td className={`num ${r.balance_due > 0 ? "tone-warn" : ""}`}>{money(r.balance_due)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ))}
    </Modal>
  );
}
