import { CircleDot, Gauge, IndianRupee, RotateCw, TrendingUp, TriangleAlert, Undo2, Users, Wrench } from "lucide-react";
import { api } from "../api";
import { AreaChart, BarList } from "../components/charts";
import { Badge, Busy, Counter, ErrorBox, ModeBadge, PageHeader, Reveal, Skeleton, Stat, useAsync } from "../components/ui";
import { compactMoney, count, dateTime, money, monthLabel, monthYear, pct } from "../format";
import type { BusinessInsights } from "../types";

const SEV_ICON = { positive: TrendingUp, neutral: CircleDot, warning: TriangleAlert } as const;

export default function Insights() {
  const { data, error, loading, reload } = useAsync(() => api.get<BusinessInsights>("/ai/business-insights"), []);

  if (error && !data) return <><PageHeader title="Business insights" /><ErrorBox message={error} onRetry={reload} /></>;
  if (!data) return <><PageHeader title="Business insights" subtitle="Reading your live figures and writing the report…" /><Skeleton kind="card" n={5} /><div className="mt" /><Skeleton kind="stats" n={6} /></>;
  const m = data.metrics;
  const n = (k: string) => (m[k] ?? null) as number | null;
  const mom = n("mom_change_pct"), q = n("quarter_change_pct");
  const num = (k: string, f: (x: number) => string) => (n(k) == null ? "—" : <Counter value={n(k)!} format={f} />);

  return (
    <div className={loading ? "refetching" : ""}>
      <PageHeader title="Business insights" subtitle={`Generated ${dateTime(data.generated_at)} from your live database`}
        actions={<button className="btn btn-primary" onClick={reload} disabled={loading}><Busy on={loading} label="Writing…"><RotateCw size={16} /> Generate new report</Busy></button>} />

      <Reveal className="card brief">
        <ModeBadge mode={data.mode} />
        <p className="lead">{data.summary}</p>
        <p className="muted small">{data.disclaimer}</p>
      </Reveal>

      <section className="stats stats-6">
        <Stat i={0} icon={IndianRupee} label="Last full month" value={num("last_full_month_revenue", compactMoney)}
          sub={mom == null ? undefined : `${mom >= 0 ? "Up" : "Down"} ${Math.abs(mom)}% on the month before`} tone={mom == null ? undefined : mom >= 0 ? "good" : "bad"} />
        <Stat i={1} icon={TrendingUp} label="Quarter on quarter" value={q == null ? "—" : <Counter value={q} format={(x) => `${x >= 0 ? "+" : ""}${x.toFixed(1)}%`} />} sub="Last 3 full months" />
        <Stat i={2} icon={Gauge} label="Fleet utilisation" value={num("fleet_utilisation_90d_pct", (x) => pct(x, 0))} sub="Booked days, last 90" />
        <Stat i={3} icon={Users} label="Repeat customers" value={num("repeat_customer_pct", (x) => pct(x, 0))} sub={`${count(n("active_customers_90d"))} active in 90 days`} />
        <Stat i={4} icon={Undo2} label="Cancellation rate" value={num("cancellation_rate_pct", (x) => pct(x, 1))} />
        <Stat i={5} icon={Wrench} label="Maintenance share" value={num("maintenance_pct_of_revenue", (x) => pct(x, 1))} sub={`${compactMoney(n("maintenance_spend") ?? 0)} spent, compared with revenue`} />
      </section>

      <section className="grid-2">
        <div className="card">
          <div className="card-head"><h3>What the data says</h3></div>
          <ul className="insights">
            {data.insights.map((i, k) => {
              const Icon = SEV_ICON[i.severity];
              return (
                <li key={k} className={`insight sev-${i.severity}`}>
                  <span className="insight-icon" role="img" aria-label={i.severity}><Icon size={17} /></span>
                  <div><div className="row gap-sm wrap"><b>{i.title}</b><Badge tone="neutral">{i.category}</Badge></div><p>{i.detail}</p></div>
                </li>
              );
            })}
          </ul>
        </div>
        <div className="card">
          <div className="card-head"><h3>Recommended actions</h3></div>
          <ul className="actions">
            {data.recommendations.map((r, k) => (
              <li key={k}><div className="row gap-sm wrap"><Badge value={r.priority}>{r.priority} priority</Badge><b>{r.action}</b></div><p className="muted">{r.rationale}</p></li>
            ))}
          </ul>
        </div>
      </section>

      <section className="grid-2">
        <div className="card">
          <div className="card-head"><h3>Revenue by month</h3></div>
          <AreaChart data={data.revenue_trend} x={(d) => d.month} y={(d) => d.revenue} xLabel={(d) => monthLabel(d.month)}
            yFormat={compactMoney} tipLabel={(d) => `${monthYear(d.month)} · ${d.rentals} rentals`} tipValue={(d) => money(d.revenue)} />
        </div>
        <div className="card">
          <div className="card-head"><h3>Least used vehicles</h3><span className="muted small">Share of the last 90 days booked</span></div>
          <BarList data={data.underutilised} label={(d) => d.name} value={(d) => d.utilisation_90d_pct} format={(v) => `${v.toFixed(0)}%`} max={100}
            sub={(d) => `${d.type} · ${d.plate_number} · ${money(d.rental_rate)}/day`} />
        </div>
      </section>
    </div>
  );
}
