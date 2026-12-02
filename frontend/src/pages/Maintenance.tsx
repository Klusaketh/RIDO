import { Plus, Wrench } from "lucide-react";
import { FormEvent, useState } from "react";
import { api, ApiError, errorMessage, fieldErrors } from "../api";
import { useApp } from "../App";
import { Badge, Busy, Empty, ErrorBox, Field, Modal, PageHeader, Presence, Skeleton, Tabs, useAsync, useConfirm, useToast } from "../components/ui";
import { date, money } from "../format";
import {
  ISSUE_TYPES, MAINTENANCE_STATUSES, type Conflict, type Maintenance as M, type MaintenanceInput,
  type MaintenanceStatus, type Vehicle,
} from "../types";
import { ConflictList } from "./Vehicles";

export default function Maintenance() {
  const [status, setStatus] = useState<"" | MaintenanceStatus>("");
  const [vehicleId, setVehicleId] = useState("");
  const { data, error, loading, reload } = useAsync(() => api.get<M[]>("/maintenance", { status, vehicle_id: vehicleId }), [status, vehicleId]);
  const vehicles = useAsync(() => api.get<Vehicle[]>("/vehicles"), []);
  const [editing, setEditing] = useState<M | "new" | null>(null);
  const confirm = useConfirm();
  const toast = useToast();

  const remove = async (m: M) => {
    if (!(await confirm({ title: "Delete maintenance job", danger: true, confirmLabel: "Delete",
      message: <>Delete job #{m.maintenance_id} ({m.description})?</> }))) return;
    try {
      await api.del(`/maintenance/${m.maintenance_id}`);
      toast("success", "Maintenance job deleted");
      reload();
    } catch (e) {
      toast("error", errorMessage(e));
    }
  };

  const complete = async (m: M) => {
    try {
      await api.patch(`/maintenance/${m.maintenance_id}`, { status: "completed", completion_date: m.completion_date ?? m.service_date });
      toast("success", "Marked completed");
      reload();
    } catch (e) {
      toast("error", errorMessage(e));
    }
  };

  return (
    <div>
      <PageHeader title="Maintenance" subtitle="Scheduled jobs block bookings for their dates."
        actions={<button className="btn btn-primary" onClick={() => setEditing("new")}><Plus size={17} /> Log maintenance</button>} />
      <div className="filters">
        <Tabs value={status} onChange={setStatus} options={[
          { value: "", label: "All" }, { value: "scheduled", label: "Scheduled" },
          { value: "in_progress", label: "In progress" }, { value: "completed", label: "Completed" },
        ]} />
        <select value={vehicleId} onChange={(e) => setVehicleId(e.target.value)} aria-label="Vehicle">
          <option value="">All vehicles</option>
          {(vehicles.data ?? []).map((v) => <option key={v.vehicle_id} value={v.vehicle_id}>{v.brand} {v.model} · {v.plate_number}</option>)}
        </select>
      </div>
      {error && <ErrorBox message={error} onRetry={reload} />}
      {!data && !error ? <Skeleton kind="table" n={8} /> : data && (
        <div className={`card card-flush ${loading ? "refetching" : ""}`}>
          {data.length === 0 ? <Empty icon={Wrench}>No maintenance jobs.</Empty> : (
            <div className="table-wrap">
              <table className="table">
                <thead><tr><th>#</th><th>Vehicle</th><th>Description</th><th>Type</th><th>Dates</th><th>Status</th><th className="num">Cost</th><th /></tr></thead>
                <tbody>
                  {data.map((m) => (
                    <tr key={m.maintenance_id}>
                      <td className="muted">{m.maintenance_id}</td>
                      <td>{m.vehicle_model}<div className="muted small mono">{m.plate_number}</div></td>
                      <td>{m.description}</td>
                      <td><Badge value={m.issue_type} /></td>
                      <td className="nowrap">{date(m.service_date)}{m.completion_date && m.completion_date !== m.service_date && <> → {date(m.completion_date)}</>}</td>
                      <td><Badge value={m.status} /></td>
                      <td className="num">{money(m.cost)}</td>
                      <td className="row-actions">
                        {m.status !== "completed" && <button className="btn btn-sm" onClick={() => complete(m)}>Complete</button>}
                        <button className="btn btn-sm" onClick={() => setEditing(m)}>Edit</button>
                        <button className="btn btn-sm btn-ghost-danger" onClick={() => remove(m)}>Delete</button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}
      <Presence>{editing && <MaintenanceForm job={editing === "new" ? null : editing} vehicles={vehicles.data ?? []}
        onClose={() => setEditing(null)} onSaved={() => { setEditing(null); reload(); }} />}</Presence>
    </div>
  );
}

function MaintenanceForm({ job, vehicles, onClose, onSaved }: {
  job: M | null; vehicles: Vehicle[]; onClose: () => void; onSaved: () => void;
}) {
  const { today } = useApp();
  const [f, setF] = useState<MaintenanceInput>(job
    ? { vehicle_id: job.vehicle_id, service_date: job.service_date, completion_date: job.completion_date, description: job.description,
        cost: job.cost, status: job.status, issue_type: job.issue_type }
    : { vehicle_id: 0, service_date: today, completion_date: null, description: "", cost: 0, status: "scheduled", issue_type: "service" });
  const [errs, setErrs] = useState<Record<string, string>>({});
  const [formError, setFormError] = useState<{ message: string; conflicts?: Conflict[] } | null>(null);
  const [busy, setBusy] = useState(false);
  const toast = useToast();
  const set = <K extends keyof MaintenanceInput>(k: K, v: MaintenanceInput[K]) => setF((p) => ({ ...p, [k]: v }));

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    setBusy(true);
    setErrs({});
    setFormError(null);
    try {
      if (job) {
        const { vehicle_id: _v, ...rest } = f;
        await api.patch(`/maintenance/${job.maintenance_id}`, rest);
      } else {
        await api.post("/maintenance", f);
      }
      toast("success", job ? "Maintenance updated" : "Maintenance logged");
      onSaved();
    } catch (err) {
      const fe = fieldErrors(err);
      setErrs(fe);
      const conflicts = err instanceof ApiError ? (err.details?.conflicts as Conflict[] | undefined) : undefined;
      if (!Object.keys(fe).length) setFormError({ message: errorMessage(err), conflicts });
    } finally {
      setBusy(false);
    }
  };

  return (
    <Modal title={job ? `Edit maintenance #${job.maintenance_id}` : "Log maintenance"} onClose={onClose}
      footer={<>
        <button className="btn" type="button" onClick={onClose}>Cancel</button>
        <button className="btn btn-primary" form="maint-form" disabled={busy || !f.vehicle_id}><Busy on={busy} label="Saving…">Save</Busy></button>
      </>}>
      <form id="maint-form" className="form-grid" onSubmit={submit}>
        {formError && (formError.conflicts?.length
          ? <div className="field-span"><div className="muted small">{formError.message}</div><ConflictList conflicts={formError.conflicts} /></div>
          : <div className="alert alert-error field-span">{formError.message}</div>)}
        <Field label="Vehicle" error={errs.vehicle_id} span>
          <select value={f.vehicle_id || ""} onChange={(e) => set("vehicle_id", Number(e.target.value))} disabled={!!job} required>
            <option value="">Select a vehicle…</option>
            {vehicles.map((v) => <option key={v.vehicle_id} value={v.vehicle_id}>{v.brand} {v.model} · {v.plate_number}</option>)}
          </select>
        </Field>
        <Field label="Description" error={errs.description} span>
          <input value={f.description} onChange={(e) => set("description", e.target.value)} required minLength={3} maxLength={500} />
        </Field>
        <Field label="Issue type" error={errs.issue_type}>
          <select value={f.issue_type} onChange={(e) => set("issue_type", e.target.value as MaintenanceInput["issue_type"])}>
            {ISSUE_TYPES.map((t) => <option key={t} value={t}>{t}</option>)}
          </select>
        </Field>
        <Field label="Status" error={errs.status}>
          <select value={f.status} onChange={(e) => set("status", e.target.value as MaintenanceStatus)}>
            {MAINTENANCE_STATUSES.map((t) => <option key={t} value={t}>{t.replace("_", " ")}</option>)}
          </select>
        </Field>
        <Field label="Service date" error={errs.service_date}>
          <input type="date" value={f.service_date} onChange={(e) => set("service_date", e.target.value)} required />
        </Field>
        <Field label="Completion date" error={errs.completion_date} hint="Optional; the vehicle is blocked until then">
          <input type="date" value={f.completion_date ?? ""} min={f.service_date} onChange={(e) => set("completion_date", e.target.value || null)} />
        </Field>
        <Field label="Cost (₹)" error={errs.cost}>
          <input type="number" min={0} step="1" value={f.cost} onChange={(e) => set("cost", Number(e.target.value))} required />
        </Field>
      </form>
    </Modal>
  );
}
