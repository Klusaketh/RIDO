import { ChevronDown, Download } from "lucide-react";
import { useState } from "react";
import { api, errorMessage } from "../api";
import { useApp } from "../App";
import { AreaChart, BarList, ColumnChart } from "../components/charts";
import { Empty, ErrorBox, PageHeader, Skeleton, useAsync, useToast } from "../components/ui";
import { compactMoney, count, date, money, monthLabel, monthYear } from "../format";
import type { MaintenanceCosts, MostRented, TopCustomer, TrendPoint } from "../types";

const EXPORTS = [
  ["rentals", "Rentals"], ["payments", "Payments"], ["vehicles", "Vehicles"], ["customers", "Customers"],
  ["most-rented", "Most rented"], ["top-customers", "Top customers"], ["revenue-trend", "Revenue trend"],
] as const;

export default function Reports() {
  const { today } = useApp();
  const [months, setMonths] = useState(12);
  const trend = useAsync(() => api.get<TrendPoint[]>("/reports/revenue-trend", { months }), [months]);
  const most = useAsync(() => api.get<MostRented[]>("/reports/most-rented", { limit: 10 }), []);
  const top = useAsync(() => api.get<TopCustomer[]>("/reports/top-customers", { limit: 10 }), []);
  const maint = useAsync(() => api.get<MaintenanceCosts>("/reports/maintenance-costs"), []);
  const [exporting, setExporting] = useState<string | null>(null);
  const toast = useToast();

  const exportCsv = async (kind: string) => {
    setExporting(kind);
    try {
      await api.download("/reports/export.csv", { kind }, `${kind}.csv`);
    } catch (e) {
      toast("error", errorMessage(e));
    } finally {
      setExporting(null);
    }
  };

  const totalRev = (trend.data ?? []).reduce((s, d) => s + d.revenue, 0);
  const totalRentals = (trend.data ?? []).reduce((s, d) => s + d.rentals, 0);

  return (
    <div>
      <PageHeader title="Reports" subtitle="Revenue, demand, customers and upkeep, straight from your records." />
      <div className="filters">
        <span className="muted small">Period</span>
        <div className="seg">
          {[3, 6, 12, 24].map((m) => (
            <button key={m} className={`seg-btn ${months === m ? "seg-on" : ""}`} onClick={() => setMonths(m)}>{m} months</button>
          ))}
        </div>
        <div className="spacer" />
        <details className="dropdown">
          <summary className="btn"><Download size={16} /> Export CSV <ChevronDown size={15} /></summary>
          <div className="dropdown-menu">
            {EXPORTS.map(([k, label]) => (
              <button key={k} className="dropdown-item" onClick={() => exportCsv(k)} disabled={exporting === k}>
                {exporting === k ? "Downloading…" : label}
              </button>
            ))}
          </div>
        </details>
      </div>

      <section className="grid-2">
        <div className="card">
          <div className="card-head"><h3>Revenue collected</h3><span className="muted small">{compactMoney(totalRev)} in {months} months</span></div>
          {trend.error ? <ErrorBox message={trend.error} onRetry={trend.reload} /> : !trend.data ? <Skeleton kind="card" n={6} /> : (
            <div className={trend.loading ? "refetching" : ""}>
              <AreaChart data={trend.data} x={(d) => d.month} y={(d) => d.revenue} xLabel={(d) => monthLabel(d.month)}
                yFormat={compactMoney} tipValue={(d) => money(d.revenue)}
                tipLabel={(d) => `${monthYear(d.month)}${d.month === today.slice(0, 7) ? " · month to date" : ""}`} />
            </div>
          )}
        </div>
        <div className="card">
          <div className="card-head"><h3>Rentals started</h3><span className="muted small">{count(totalRentals)} non-cancelled</span></div>
          {!trend.data ? <Skeleton kind="card" n={6} /> : (
            <div className={trend.loading ? "refetching" : ""}>
              <ColumnChart data={trend.data} x={(d) => d.month} y={(d) => d.rentals} xLabel={(d) => monthLabel(d.month)}
                yFormat={(n) => count(n)} tipLabel={(d) => monthYear(d.month)} tipValue={(d) => `${d.rentals} rentals`} height={240} />
            </div>
          )}
        </div>
      </section>

      <section className="grid-2">
        <div className="card">
          <div className="card-head"><h3>Most rented vehicles</h3><span className="muted small">By number of rentals</span></div>
          {most.error ? <ErrorBox message={most.error} /> : !most.data ? <Skeleton kind="card" n={6} /> : most.data.length === 0 ? <Empty>No rentals yet.</Empty> : (
            <BarList data={most.data} label={(d) => <>{d.brand} {d.model} <span className="muted small mono">{d.plate_number}</span></>}
              value={(d) => d.rentals} format={(n) => `${n} rentals`}
              sub={(d) => `${d.type} · ${d.days_booked} days booked · ${compactMoney(d.revenue)} billed`} />
          )}
        </div>
        <div className="card">
          <div className="card-head"><h3>Top customers</h3><span className="muted small">By amount paid</span></div>
          {top.error ? <ErrorBox message={top.error} /> : !top.data ? <Skeleton kind="card" n={6} /> : top.data.length === 0 ? <Empty>No customers yet.</Empty> : (
            <BarList data={top.data} label={(d) => d.name} value={(d) => d.total_spent} format={money}
              sub={(d) => `${d.rentals} rentals · last ${date(d.last_rental)}`} />
          )}
        </div>
      </section>

      <section className="grid-2-1">
        <div className="card">
          <div className="card-head"><h3>Maintenance spend by month</h3></div>
          {maint.error ? <ErrorBox message={maint.error} /> : !maint.data ? <Skeleton kind="card" n={6} /> : (
            <ColumnChart data={maint.data.by_month} x={(d) => d.month} y={(d) => d.cost} xLabel={(d) => monthLabel(d.month)}
              yFormat={compactMoney} tipLabel={(d) => `${monthYear(d.month)} · ${d.jobs} jobs`} tipValue={(d) => money(d.cost)} series={2} />
          )}
        </div>
        <div className="card">
          <div className="card-head"><h3>By issue type</h3></div>
          {maint.data && (
            <BarList data={maint.data.by_issue_type} label={(d) => d.issue_type.replace(/^\w/, (c) => c.toUpperCase())}
              value={(d) => d.cost} format={money} sub={(d) => `${d.jobs} jobs`} series={2} />
          )}
          <div className="card-head mt"><h3>Costliest vehicles</h3></div>
          {maint.data && (
            <BarList data={maint.data.top_vehicles.slice(0, 5)} label={(d) => `${d.brand} ${d.model}`}
              value={(d) => d.cost} format={compactMoney} sub={(d) => `${d.plate_number} · ${d.jobs} jobs`} series={2} />
          )}
        </div>
      </section>
    </div>
  );
}
