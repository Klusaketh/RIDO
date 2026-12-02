import { motion } from "framer-motion";
import {
  CalendarClock, CarFront, CreditCard, IndianRupee, KeyRound, type LucideIcon, Plus, RotateCw, ShieldCheck, Undo2, Users, WalletCards, Wrench,
} from "lucide-react";
import { Link } from "react-router-dom";
import { api } from "../api";
import { AreaChart, BarList, SegmentBar } from "../components/charts";
import { Badge, Counter, EASE, Empty, ErrorBox, PageHeader, Reveal, Route, Skeleton, Stat, useAsync } from "../components/ui";
import { VehicleCell, VehiclePhoto } from "../components/vehicles";
import { compactMoney, count, date, isoDate, money, monthLabel, monthYear, shortDate } from "../format";
import type { ActivityEvent, Dashboard as D, TrendPoint } from "../types";

const EVENT: Record<ActivityEvent["kind"], { icon: LucideIcon; text: (e: ActivityEvent) => string }> = {
  booked: { icon: KeyRound, text: (e) => `${e.who} booked ${e.vehicle}` },
  returned: { icon: Undo2, text: (e) => `${e.who} returned ${e.vehicle}${e.amount ? " late" : ""}` },
  paid: { icon: CreditCard, text: (e) => `${e.who} paid for ${e.vehicle}` },
  maintenance: { icon: Wrench, text: (e) => `${e.vehicle}: ${e.who}` },
};

function dayLabel(at: string, today: string) {
  const d = isoDate(new Date(at));
  const diff = Math.round((new Date(today).getTime() - new Date(d).getTime()) / 86400000);
  return diff <= 0 ? "Today" : diff === 1 ? "Yesterday" : shortDate(d);
}

/** Decorative trace of the same monthly revenue shown in the chart below. */
function HeroLine({ data }: { data: TrendPoint[] }) {
  const pts = data.slice(0, -1).map((d) => d.revenue);
  if (pts.length < 2) return null;
  const max = Math.max(1, ...pts), min = Math.min(...pts);
  const path = pts.map((v, i) => `${i ? "L" : "M"}${(i / (pts.length - 1)) * 400},${54 - ((v - min) / (max - min || 1)) * 42}`).join("");
  return (
    <svg className="kpi-hero-line" viewBox="0 0 400 64" preserveAspectRatio="none" fill="none" aria-hidden>
      <motion.path d={path} stroke="#200c03" strokeWidth="3" vectorEffect="non-scaling-stroke" strokeLinejoin="round" opacity="0.55"
        initial={{ pathLength: 0 }} animate={{ pathLength: 1 }} transition={{ duration: 1.1, ease: EASE, delay: 0.2 }} />
    </svg>
  );
}

export default function Dashboard() {
  const { data, error, loading, reload } = useAsync(() => api.get<D>("/reports/dashboard"), []);

  if (error && !data) return <><PageHeader title="Dashboard" /><ErrorBox message={error} onRetry={reload} /></>;
  if (!data) return <><PageHeader title="Dashboard" /><Skeleton kind="stats" n={4} /><Skeleton kind="card" n={8} /></>;

  const s = data.summary;
  const trend = data.revenue_trend;
  const lastFull = trend.length > 1 ? trend[trend.length - 2] : null;
  const prevFull = trend.length > 2 ? trend[trend.length - 3] : null;
  const mom = lastFull && prevFull && prevFull.revenue ? ((lastFull.revenue - prevFull.revenue) / prevFull.revenue) * 100 : null;

  return (
    <div className={loading ? "refetching" : ""}>
      <PageHeader title="Dashboard" subtitle={`Live figures as of ${date(data.as_of)}`}
        actions={<>
          <button className="btn" onClick={reload}><RotateCw size={16} /> Refresh</button>
          <Link className="btn btn-primary" to="/rentals?new=1"><Plus size={17} /> New booking</Link>
        </>} />

      <section className="kpis" aria-label="Key figures">
        <Reveal className="stat kpi-hero">
          <div className="stat-label"><IndianRupee size={16} aria-hidden />Total revenue collected</div>
          <div className="stat-value"><Counter value={s.total_revenue} format={compactMoney} /></div>
          <div className="stat-sub">{compactMoney(s.revenue_this_month)} so far this month</div>
          {mom != null && <div className="stat-sub">{lastFull && monthLabel(lastFull.month)} was {mom >= 0 ? "up" : "down"} {Math.abs(mom).toFixed(1)}% on {prevFull && monthLabel(prevFull.month)}</div>}
          <HeroLine data={trend} />
        </Reveal>
        <Stat i={1} icon={KeyRound} label="Active rentals" value={<Counter value={s.active_rentals} format={count} />}
          sub={s.overdue_rentals ? `${s.overdue_rentals} overdue` : "None overdue"} tone={s.overdue_rentals ? "bad" : undefined} />
        <Stat i={2} icon={CarFront} label="Available vehicles" value={<><Counter value={s.available_vehicles} format={count} /><span className="muted" style={{ fontSize: "0.62em" }}> of {s.total_vehicles}</span></>}
          sub={s.under_maintenance ? `${s.under_maintenance} in the workshop` : "None in the workshop"} />
        <Stat i={3} icon={Users} label="Total customers" value={<Counter value={s.total_customers} format={count} />} sub={`${count(s.completed_rentals)} rentals completed`} />
        <Stat i={4} icon={CalendarClock} label="Upcoming bookings" value={<Counter value={s.upcoming_reservations} format={count} />} sub="Reserved, not picked up yet" />
        <Stat i={5} icon={WalletCards} label="Outstanding" value={<Counter value={s.outstanding_amount} format={compactMoney} />} sub="Unpaid rental balances" tone={s.outstanding_amount > 0 ? "warn" : undefined} />
        <Stat i={6} icon={Wrench} label="Service due" value={<Counter value={data.service_due.length} format={count} />} sub="Within 14 days or overdue" />
      </section>

      <section className="grid-2-1">
        <div className="col">
          <div className="card">
            <div className="card-head">
              <h3>Revenue by month</h3>
              <span className="muted small">{monthLabel(data.as_of.slice(0, 7))} is month to date</span>
            </div>
            {trend.length ? (
              <AreaChart data={trend} x={(d) => d.month} y={(d) => d.revenue} height={280}
                xLabel={(d) => monthLabel(d.month)} yFormat={compactMoney}
                tipLabel={(d) => `${monthYear(d.month)} · ${d.rentals} rentals${d.month === data.as_of.slice(0, 7) ? " · month to date" : ""}`}
                tipValue={(d) => money(d.revenue)} />
            ) : <Empty>No revenue yet.</Empty>}
          </div>
          <div className="card card-flush">
            <div className="card-head" style={{ padding: "20px 22px 0" }}>
              <h3>Recent bookings</h3>
              <Link to="/rentals" className="link small">All rentals</Link>
            </div>
            <div className="table-wrap">
              <table className="table table-cards">
                <thead><tr><th>Vehicle</th><th>Customer</th><th>Trip</th><th>Status</th><th className="num">Amount</th></tr></thead>
                <tbody>
                  {data.recent_bookings.map((r) => (
                    <tr key={r.rental_id}>
                      <td><VehicleCell name={`${r.vehicle_brand} ${r.vehicle_model}`} type={r.vehicle_type} sub={`#${r.rental_id} · ${r.plate_number}`} /></td>
                      <td>{r.customer_name}</td>
                      <td><Route small from={r.rental_date} to={r.return_date} /></td>
                      <td><Badge value={r.status} /></td>
                      <td className="num">{money(r.total_amount + r.late_fee)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
          <div className="card">
            <div className="card-head"><h3>Recent activity</h3></div>
            {data.recent_activity.length === 0 ? <Empty>No activity yet.</Empty> : (
              <ul className="timeline">
                {data.recent_activity.map((e, i) => {
                  const { icon: Icon, text } = EVENT[e.kind];
                  return (
                    <motion.li key={`${e.kind}-${e.ref}-${e.at}`} initial={{ opacity: 0, x: 14 }} animate={{ opacity: 1, x: 0 }} transition={{ duration: 0.35, ease: EASE, delay: 0.15 + i * 0.04 }}>
                      <span className={`tl-icon tl-${e.kind}`} aria-hidden><Icon size={16} /></span>
                      <div><div>{text(e)}</div><div className="muted small">{dayLabel(e.at, data.as_of)}</div></div>
                      {e.amount != null && <span className="num">{money(e.amount)}</span>}
                    </motion.li>
                  );
                })}
              </ul>
            )}
          </div>
        </div>

        <div className="col">
          <div className="card">
            <div className="card-head"><h3>Most rented</h3><Link to="/reports" className="link small">Reports</Link></div>
            <ol className="rank">
              {data.most_rented.map((v) => (
                <li key={v.vehicle_id}>
                  <VehiclePhoto className="vthumb" name={`${v.brand} ${v.model}`} type={v.type} />
                  <div><b>{v.model}</b><div className="muted small">{v.brand} · {compactMoney(v.revenue)}</div></div>
                  <div className="rank-val"><b>{v.rentals}</b><div className="muted small">rentals</div></div>
                </li>
              ))}
            </ol>
          </div>
          <div className="card">
            <div className="card-head"><h3>Maintenance alerts</h3><Link to="/maintenance" className="link small">Maintenance</Link></div>
            {data.service_due.length === 0 ? <Empty icon={ShieldCheck}>No service is due in the next 14 days.</Empty> : (
              <ul className="list">
                {data.service_due.slice(0, 5).map((v) => (
                  <li key={v.vehicle_id} className="list-row">
                    <VehicleCell name={`${v.brand} ${v.model}`} type={v.type} sub={`Due ${date(v.next_service_due)}`} />
                    {v.days_left < 0 ? <Badge tone="bad">{Math.abs(v.days_left)}d overdue</Badge>
                      : <Badge tone="warn">{v.days_left === 0 ? "Today" : `In ${v.days_left}d`}</Badge>}
                  </li>
                ))}
              </ul>
            )}
          </div>
          <div className="card">
            <div className="card-head"><h3>Payment methods</h3><span className="muted small">Share of amount paid</span></div>
            {data.payment_methods.length
              ? <SegmentBar data={data.payment_methods} label={(d) => d.method} value={(d) => d.amount} format={compactMoney} />
              : <Empty icon={CreditCard}>No payments yet.</Empty>}
          </div>
          <div className="card">
            <div className="card-head"><h3>Rentals by vehicle type</h3></div>
            <BarList data={data.rentals_by_type} label={(d) => d.type} value={(d) => d.rentals} format={count}
              sub={(d) => `${d.fleet_size} in fleet · ${compactMoney(d.revenue)}`} />
          </div>
        </div>
      </section>
    </div>
  );
}
