import { AnimatePresence } from "framer-motion";
import { CalendarX2, Flame, KeyRound, ReceiptText, Star } from "lucide-react";
import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { api, errorMessage } from "../api";
import { useApp } from "../App";
import { BookingDrawer, type BookingPrefill } from "../components/booking";
import { Badge, Empty, ErrorBox, Field, PageHeader, Presence, Reveal, RoadScene, Route, Skeleton, useAsync, useConfirm, useToast } from "../components/ui";
import { fixEnd, NO_FILTERS, tripDays, useVehicleFilters, VehicleCard, VehiclePhoto, VehicleToolbar } from "../components/vehicles";
import { addDays, date, money } from "../format";
import type { PortalVehicle, Rental } from "../types";
import { InvoiceModal } from "./Rentals";

export function BrowseVehicles() {
  const { today, name } = useApp();
  const nav = useNavigate();
  const [start, setStart] = useState(() => addDays(today, 1));
  const [end, setEnd] = useState(() => addDays(today, 3));
  const [booking, setBooking] = useState<BookingPrefill | null>(null);
  const [booked, setBooked] = useState(false);
  const { data, error, loading, reload } = useAsync(
    () => (start && end >= start ? api.get<PortalVehicle[]>("/portal/vehicles", { from: start, to: end }) : Promise.resolve([] as PortalVehicle[])), [start, end]);
  const days = data?.[0]?.estimate.days ?? tripDays(start, end);
  const { f, setF, rows, ceiling, trip, score, scoring, ready } = useVehicleFilters(data, { start, days: tripDays(start, end), endpoint: "/portal/recommendations" });

  return (
    <div>
      <section className="hero">
        <RoadScene />
        <h1>{name ? `Hi ${name.split(" ")[0]}, where to next?` : "Where to next?"}</h1>
        <p className="hero-sub">Set your dates. You'll only see vehicles that are free the whole time.</p>
        <div className="trip">
          <Field label="Pick-up"><input type="date" value={start} min={today} onChange={(e) => { setStart(e.target.value); setEnd(fixEnd(e.target.value, end)); }} /></Field>
          <Field label="Return"><input type="date" value={end} min={start} max={start ? addDays(start, 90) : undefined} onChange={(e) => setEnd(e.target.value)} /></Field>
          <div className="trip-days" role="status">{days} day{days === 1 ? "" : "s"}</div>
        </div>
      </section>

      <VehicleToolbar f={f} setF={setF} ceiling={ceiling} count={rows.length} trip={trip} />
      {error && <ErrorBox message={error} onRetry={reload} />}
      {(!data || !ready) && !error ? <Skeleton kind="cards" n={8} /> : data && (rows.length === 0
        ? <Empty action={<button className="btn" onClick={() => setF({ ...NO_FILTERS, sort: f.sort })}>Clear filters</button>}>Nothing matches. Try other dates or fewer filters.</Empty>
        : (
          <div className={`vgrid ${loading || scoring ? "refetching" : ""}`}>
            <AnimatePresence mode="popLayout">
              {rows.map((v, i) => (
                <VehicleCard key={v.vehicle_id} v={v} i={i} layout
                  status={<Badge><span className="dot dot-good" />Free for your dates</Badge>}
                  tag={score(v.vehicle_id) != null && i < 3 ? <Badge><Star size={12} />{score(v.vehicle_id)}/100 match</Badge>
                    : (v.popularity_rank ?? 99) <= 3 ? <Badge><Flame size={12} />Popular</Badge> : undefined}
                  action={<button className="btn btn-primary" aria-label={`Book ${v.brand} ${v.model}`}
                    onClick={() => { setBooked(false); setBooking({ vehicle_id: v.vehicle_id, rental_date: start, return_date: end }); }}>Book</button>} />
              ))}
            </AnimatePresence>
          </div>
        ))}
      <Presence>
        {booking && <BookingDrawer portal prefill={booking} onBooked={() => setBooked(true)}
          onClose={() => { setBooking(null); if (booked) nav("/my-bookings"); }} />}
      </Presence>
    </div>
  );
}

export function MyBookings() {
  const { data, error, loading, reload } = useAsync(() => api.get<Rental[]>("/portal/rentals"), []);
  const [invoiceId, setInvoiceId] = useState<number | null>(null);
  const confirm = useConfirm();
  const toast = useToast();

  const cancel = async (r: Rental) => {
    const ok = await confirm({
      title: "Cancel this booking?", danger: true, confirmLabel: "Cancel booking",
      message: <><b>{r.vehicle_brand} {r.vehicle_model}</b>, {date(r.rental_date)} to {date(r.return_date)}. The vehicle becomes free for other customers.</>,
    });
    if (!ok) return;
    try {
      await api.post(`/portal/rentals/${r.rental_id}/cancel`);
      toast("success", "Booking cancelled");
    } catch (e) {
      toast("error", errorMessage(e));
    }
    reload();
  };

  const active = (data ?? []).filter((r) => r.status === "reserved" || r.status === "ongoing");
  const past = (data ?? []).filter((r) => r.status === "completed" || r.status === "cancelled");
  const list = (rows: Rental[]) => (
    <div className={`vgrid ${loading ? "refetching" : ""}`}>
      {rows.map((r, i) => (
        <Reveal key={r.rental_id} i={i} className="vcard bk">
          <VehiclePhoto name={`${r.vehicle_brand} ${r.vehicle_model}`} type={r.vehicle_type} />
          <div className="vcard-tags"><span><Badge tone="neutral">#{r.rental_id}</Badge></span></div>
          <div className="vcard-body">
            <div className="bk-title">
              <h3 className="vcard-name"><small>{r.vehicle_brand}</small>{r.vehicle_model}</h3>
              <span><Badge value={r.status} />{r.is_overdue && <> <Badge tone="bad">Overdue</Badge></>}</span>
            </div>
            <Route from={r.rental_date} to={r.return_date} label={money(r.total_amount + r.late_fee)} />
            <div className="muted small">
              {r.status === "cancelled" ? "Cancelled" : r.balance_due > 0 ? `${money(r.balance_due)} to pay at the desk` : "Fully paid"}
              {r.status !== "cancelled" && <> · <span className="mono">{r.plate_number}</span></>}
              {r.actual_return_date && ` · returned ${date(r.actual_return_date)}`}
            </div>
          </div>
          <div className="vcard-actions">
            <button className="btn btn-sm" onClick={() => setInvoiceId(r.rental_id)}><ReceiptText size={15} /> Invoice</button>
            {r.status === "reserved" && <button className="btn btn-sm" onClick={() => cancel(r)}><CalendarX2 size={15} /> Cancel</button>}
          </div>
        </Reveal>
      ))}
    </div>
  );

  return (
    <div>
      <PageHeader title="My bookings" subtitle="You pay at the rental desk. Payments are simulated in this demo."
        actions={<Link className="btn btn-primary" to="/">Book a vehicle</Link>} />
      {error && <ErrorBox message={error} onRetry={reload} />}
      {!data && !error ? <Skeleton kind="cards" n={3} /> : data && (data.length === 0
        ? <div className="card"><Empty icon={KeyRound} action={<Link className="btn btn-primary" to="/">Find a vehicle</Link>}>No bookings yet. Your first ride is a few taps away.</Empty></div>
        : <>
          {active.length > 0 && <><h3 className="section-title">Upcoming and current</h3>{list(active)}</>}
          {past.length > 0 && <><h3 className="section-title">Past</h3>{list(past)}</>}
        </>)}
      <Presence>{invoiceId && <InvoiceModal rentalId={invoiceId} base="/portal/rentals" onClose={() => setInvoiceId(null)} />}</Presence>
    </div>
  );
}
