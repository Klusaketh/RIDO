import { api } from "../api";
import { useApp } from "../App";
import { Badge, ErrorBox, PageHeader, Skeleton, useAsync } from "../components/ui";
import { dateTime } from "../format";
import type { SystemSettings } from "../types";

export default function Settings() {
  const { email, logout } = useApp();
  const { data, error, reload } = useAsync(() => api.get<SystemSettings>("/settings"), []);

  return (
    <div>
      <PageHeader title="Settings" subtitle="Read-only system configuration. Change these in the backend environment." />
      {error && <ErrorBox message={error} onRetry={reload} />}
      {!data && !error ? <Skeleton kind="card" n={6} /> : data && (
        <section className="grid-2">
          <div className="card">
            <div className="card-head"><h3>Business</h3></div>
            <dl className="kv">
              <dt>Timezone</dt><dd>{data.timezone}</dd>
              <dt>Currency</dt><dd>{data.currency}</dd>
              <dt>Late fee</dt><dd>{data.late_fee_multiplier}× daily rate per extra day</dd>
              <dt>Payments</dt><dd><Badge tone="warn">{data.payments}</Badge></dd>
            </dl>
          </div>
          <div className="card">
            <div className="card-head"><h3>AI provider</h3></div>
            <dl className="kv">
              <dt>Provider</dt><dd>{data.ai.provider} · {data.ai.model}</dd>
              <dt>Status</dt><dd>{data.ai.configured ? <Badge tone="good">Configured</Badge> : <Badge tone="neutral">Not configured — rule-based mode</Badge>}</dd>
              <dt>Last success</dt><dd>{dateTime(data.ai.last_success)}</dd>
              <dt>Last error</dt><dd className="small">{data.ai.last_error ?? "—"}</dd>
            </dl>
          </div>
          <div className="card">
            <div className="card-head"><h3>Session</h3></div>
            <dl className="kv">
              <dt>Signed in as</dt><dd>{email}</dd>
              <dt>Session length</dt><dd>{Math.round(data.jwt_expire_minutes / 60)} hours</dd>
            </dl>
            <button className="btn mt" onClick={logout}>Sign out</button>
          </div>
          <div className="card">
            <div className="card-head"><h3>Architecture</h3></div>
            <ul className="list">{data.architecture.map((a) => <li key={a} className="list-row">{a}</li>)}</ul>
            <div className="muted small mt">Allowed origins: {data.cors_origins.join(", ")}</div>
          </div>
        </section>
      )}
    </div>
  );
}
