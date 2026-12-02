"""Applies schema.sql and seeds realistic demo data (idempotent).

Usage (from vehicle-rental/backend, with .env configured):
    python ../database/seed.py            # schema + admin + demo data (skips data if present)
    python ../database/seed.py --reset    # wipe all rows and reseed
Dates are generated relative to today, so the dashboard always looks current.
"""
import random
import sys
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from sqlalchemy import text  # noqa: E402

from app.core.config import get_settings, today  # noqa: E402
from app.core.database import get_engine  # noqa: E402
from app.core.security import hash_password  # noqa: E402

rnd = random.Random(42)

# plate, brand, model, type, rate, transmission, seats, fuel, popularity weight
FLEET = [
    ("TS09EA1234", "Maruti Suzuki", "Swift", "Hatchback", 1400, "Manual", 5, "Petrol", 1.4),
    ("TS09EB2241", "Maruti Suzuki", "Baleno", "Hatchback", 1600, "Automatic", 5, "Petrol", 1.2),
    ("TS10EC3310", "Hyundai", "i20", "Hatchback", 1700, "Manual", 5, "Petrol", 1.0),
    ("TS08ED4471", "Tata", "Tiago EV", "Hatchback", 1800, "Automatic", 5, "Electric", 0.8),
    ("TS07EE5523", "Maruti Suzuki", "Wagon R", "Hatchback", 1200, "Manual", 5, "CNG", 0.9),
    ("TS09EF6612", "Honda", "City", "Sedan", 2500, "Automatic", 5, "Petrol", 1.3),
    ("TS09EG7734", "Hyundai", "Verna", "Sedan", 2600, "Automatic", 5, "Petrol", 1.0),
    ("TS11EH8845", "Maruti Suzuki", "Dzire", "Sedan", 1800, "Manual", 5, "Petrol", 1.5),
    ("TS12EJ9956", "Skoda", "Slavia", "Sedan", 2800, "Manual", 5, "Petrol", 0.4),
    ("TS09EK1067", "Hyundai", "Creta", "SUV", 3200, "Automatic", 5, "Diesel", 1.6),
    ("TS09EL2178", "Mahindra", "XUV700", "SUV", 4200, "Automatic", 7, "Diesel", 1.1),
    ("TS10EM3289", "Tata", "Nexon EV", "SUV", 3000, "Automatic", 5, "Electric", 0.9),
    ("TS08EN4390", "Kia", "Seltos", "SUV", 3300, "Manual", 5, "Petrol", 1.0),
    ("TS09EP5401", "Mahindra", "Thar", "SUV", 3800, "Manual", 4, "Diesel", 1.2),
    ("TS07EQ6512", "Maruti Suzuki", "Brezza", "SUV", 2700, "Manual", 5, "Petrol", 0.7),
    ("TS09ER7623", "Toyota", "Fortuner", "SUV", 6500, "Automatic", 7, "Diesel", 0.5),
    ("TS09ES8734", "Toyota", "Innova Crysta", "MUV", 4500, "Manual", 7, "Diesel", 1.4),
    ("TS10ET9845", "Maruti Suzuki", "Ertiga", "MUV", 2800, "Manual", 7, "CNG", 1.1),
    ("TS11EU1956", "Kia", "Carens", "MUV", 3500, "Automatic", 7, "Diesel", 0.6),
    ("TS09EV2067", "Toyota", "Innova Hycross", "MUV", 5200, "Automatic", 7, "Hybrid", 0.3),
    ("TS09EW3178", "Mercedes-Benz", "C-Class", "Luxury", 12000, "Automatic", 5, "Petrol", 0.35),
    ("TS09EX4289", "BMW", "3 Series", "Luxury", 11500, "Automatic", 5, "Diesel", 0.3),
    ("TS09EY5390", "Audi", "Q5", "Luxury", 14000, "Automatic", 5, "Petrol", 0.15),
    ("TS09EZ6401", "Royal Enfield", "Classic 350", "Bike", 900, "Manual", 2, "Petrol", 1.3),
    ("TS10FA7512", "Royal Enfield", "Himalayan", "Bike", 1300, "Manual", 2, "Petrol", 0.9),
    ("TS09FB8623", "Bajaj", "Pulsar NS200", "Bike", 700, "Manual", 2, "Petrol", 0.6),
    ("TS08FC9734", "KTM", "Duke 390", "Bike", 1200, "Manual", 2, "Petrol", 0.5),
    ("TS09FD1845", "Honda", "Activa 6G", "Scooter", 400, "Automatic", 2, "Petrol", 1.3),
    ("TS09FE2956", "TVS", "Jupiter", "Scooter", 380, "Automatic", 2, "Petrol", 0.7),
    ("TS10FF3067", "Ather", "450X", "Scooter", 550, "Automatic", 2, "Electric", 0.25),
]

FIRST = ["Aarav", "Vivaan", "Aditya", "Arjun", "Sai", "Reyansh", "Krishna", "Ishaan", "Rohan", "Karthik",
         "Ananya", "Diya", "Saanvi", "Aadhya", "Priya", "Sneha", "Meera", "Kavya", "Lakshmi", "Pooja",
         "Rahul", "Vikram", "Suresh", "Ravi", "Nikhil", "Harsha", "Pranav", "Akhil", "Divya", "Swathi",
         "Neha", "Shreya", "Varun", "Manoj", "Deepak", "Tejas", "Bhavana", "Keerthi", "Sandeep", "Abhinav",
         "Farhan", "Imran", "Joseph", "Gurpreet", "Ayesha"]
LAST = ["Reddy", "Sharma", "Rao", "Kumar", "Patel", "Iyer", "Naidu", "Gupta", "Verma", "Nair", "Menon",
        "Joshi", "Chowdary", "Varma", "Singh", "Das", "Pillai", "Khan", "Mehta", "Agarwal"]
AREAS = ["Banjara Hills", "Jubilee Hills", "Gachibowli", "Madhapur", "Kondapur", "Kukatpally", "Secunderabad",
         "Begumpet", "Ameerpet", "Miyapur", "Hitech City", "Manikonda", "LB Nagar", "Uppal", "Dilsukhnagar"]
STATES = ["TS", "AP", "KA", "MH", "TN"]

PEAKS = [(1, 26), (3, 14), (8, 15), (10, 2), (10, 20), (11, 1), (12, 25), (12, 31)]


def demand(d: date) -> float:
    w = 1.0 + (0.6 if d.weekday() >= 4 else 0)
    for m, day in PEAKS:
        try:
            p = date(d.year, m, day)
        except ValueError:
            continue
        if abs((d - p).days) <= 3:
            w += 1.2
    if d.month in (5, 6, 12):          # summer holidays / year end
        w += 0.4
    return w


def build_rentals(t: date, n_customers: int, vehicle_rates: list[tuple[int, float, float]]) -> list[dict]:
    out = []
    start_window = t - timedelta(days=365)
    for vid, rate, pop in vehicle_rates:
        d = start_window + timedelta(days=rnd.randint(0, 20))
        while d < t + timedelta(days=25):
            gap_scale = 4.5 / pop
            d += timedelta(days=max(1, int(rnd.expovariate(1 / gap_scale))))
            if rnd.random() > min(1.0, demand(d) / 1.7) and d < t:
                continue
            length = rnd.choice([1, 1, 2, 2, 2, 3, 3, 4, 5, 7])
            end = d + timedelta(days=length)
            if d > t + timedelta(days=25):
                break
            out.append({"vehicle_id": vid, "rate": rate, "start": d, "end": end,
                        "customer_id": rnd.randint(1, n_customers)})
            d = end + timedelta(days=1)        # inclusive ranges: next booking starts after the return day
    return out


def main(reset: bool) -> None:
    eng = get_engine()
    schema = (Path(__file__).parent / "schema.sql").read_text(encoding="utf-8")
    with eng.begin() as c:
        c.exec_driver_sql(schema)
        s = get_settings()
        if s.admin_password:
            c.execute(text("""INSERT INTO admins (email, password_hash) VALUES (lower(:e), :h)
                              ON CONFLICT (email) DO UPDATE SET password_hash = EXCLUDED.password_hash"""),
                      {"e": s.admin_email, "h": hash_password(s.admin_password)})
            print(f"admin ready: {s.admin_email}")
        else:
            print("ADMIN_PASSWORD not set - admin not created")
        if reset:
            c.exec_driver_sql("TRUNCATE payments, maintenance, rentals, customers, vehicles RESTART IDENTITY CASCADE")
            print("all demo rows wiped")
        if c.execute(text("SELECT COUNT(*) FROM vehicles")).scalar():
            print("data already present - skipping demo data (use --reset to reseed)")
            return

        t = today()
        # customers
        used = set()
        for i in range(45):
            while True:
                fn, ln = rnd.choice(FIRST), rnd.choice(LAST)
                if (fn, ln) not in used:
                    used.add((fn, ln))
                    break
            st = rnd.choice(STATES)
            c.execute(text("""INSERT INTO customers (name, email, phone, driver_license, address, created_at)
                              VALUES (:n, :e, :p, :dl, :a, :ca)"""), {
                "n": f"{fn} {ln}", "e": f"{fn.lower()}.{ln.lower()}{i % 7 or ''}@example.com",
                "p": f"+91 9{rnd.randint(100000000, 999999999)}",
                "dl": f"{st}{rnd.randint(1, 15):02d}{rnd.randint(2008, 2022)}{rnd.randint(1000000, 9999999)}",
                "a": f"{rnd.randint(1, 450)}-{rnd.randint(1, 99)}, {rnd.choice(AREAS)}, Hyderabad",
                "ca": t - timedelta(days=rnd.randint(5, 400))})
        # vehicles
        vr = []
        for plate, brand, model, vtype, rate, tr, seats, fuel, pop in FLEET:
            vid = c.execute(text("""INSERT INTO vehicles (plate_number, brand, model, type, rental_rate, transmission,
                                    seating_capacity, fuel_type, created_at)
                                    VALUES (:p,:b,:m,:t,:r,:tr,:s,:f, :ca) RETURNING vehicle_id"""),
                            {"p": plate, "b": brand, "m": model, "t": vtype, "r": rate, "tr": tr, "s": seats,
                             "f": fuel, "ca": t - timedelta(days=400)}).scalar()
            vr.append((vid, float(rate), pop))
        # rentals + payments
        rentals = build_rentals(t, 45, vr)
        risky = {3, 11, 27}          # a few customers with late/unpaid/damage patterns
        stats = {"completed": 0, "ongoing": 0, "reserved": 0, "cancelled": 0}
        ongoing_seen: set[int] = set()
        damage_rentals = []
        for r in rentals:
            days = max(1, (r["end"] - r["start"]).days)
            total = r["rate"] * days
            late_fee, actual, damage, notes = 0.0, None, False, None
            if r["end"] < t:
                status = "cancelled" if rnd.random() < 0.06 else "completed"
                if status == "completed":
                    late_p = 0.35 if r["customer_id"] in risky else 0.07
                    if rnd.random() < late_p:
                        late = rnd.randint(1, 2)
                        actual = r["end"] + timedelta(days=late)
                        late_fee = r["rate"] * late
                    else:
                        actual = r["end"]
                    if rnd.random() < (0.2 if r["customer_id"] in risky else 0.025):
                        damage, notes = True, rnd.choice(["Scratch on rear bumper", "Dent on left door",
                                                          "Cracked tail lamp", "Interior seat stain",
                                                          "Side mirror damaged"])
            elif r["start"] <= t:
                if r["vehicle_id"] in ongoing_seen:
                    continue
                status = "ongoing"
                ongoing_seen.add(r["vehicle_id"])
            else:
                status = "cancelled" if rnd.random() < 0.05 else "reserved"
            stats[status] += 1
            created = r["start"] - timedelta(days=rnd.randint(0, 10))
            rid = c.execute(text("""INSERT INTO rentals (customer_id, vehicle_id, rental_date, return_date,
                                    actual_return_date, total_amount, late_fee, status, damage_reported, damage_notes, created_at)
                                    VALUES (:c,:v,:s,:e,:a,:tot,:lf,:st,:d,:n,:ca) RETURNING rental_id"""),
                            {"c": r["customer_id"], "v": r["vehicle_id"], "s": r["start"], "e": r["end"], "a": actual,
                             "tot": total, "lf": late_fee, "st": status, "d": damage, "n": notes, "ca": created}).scalar()
            if damage:
                damage_rentals.append((r["vehicle_id"], actual, notes, rid))
            method = rnd.choices(["UPI", "Card", "Cash"], weights=[55, 30, 15])[0]
            due = total + late_fee
            if status == "completed":
                unpaid_p = 0.3 if r["customer_id"] in risky else 0.03
                if rnd.random() < unpaid_p:
                    if rnd.random() < 0.5:
                        _pay(c, rid, round(due * 0.5, 2), method, "paid", actual)
                    _pay(c, rid, round(due * 0.5, 2), method, "pending", actual)
                else:
                    _pay(c, rid, due, method, "paid", actual)
            elif status == "ongoing":
                _pay(c, rid, round(total * 0.5, 2), method, "paid", r["start"])
            elif status == "reserved" and rnd.random() < 0.5:
                _pay(c, rid, round(total * 0.3, 2), method, "paid", created if created <= t else t)
        # maintenance
        mcount = 0
        for vid, rate, pop in vr:
            interval = 60 if FLEET[vid - 1][3] in ("Bike", "Scooter") else 90
            d = t - timedelta(days=360 - rnd.randint(0, 40))
            last = None
            overdue = vid in (6, 14, 25)
            while d < t - timedelta(days=5):
                if overdue and d > t - timedelta(days=interval + 25):
                    break
                cost = rnd.randint(900, 2500) if interval == 60 else rnd.randint(3500, 9000)
                for _ in range(30):                     # slide to the next day the vehicle is not out on rent
                    if _free(c, vid, d) or d >= t - timedelta(days=1):
                        break
                    d += timedelta(days=1)
                if _free(c, vid, d) and d < t:
                    c.execute(text("""INSERT INTO maintenance (vehicle_id, service_date, completion_date, description,
                                      cost, status, issue_type) VALUES (:v,:d,:d,:desc,:cost,'completed','service')"""),
                              {"v": vid, "d": d, "desc": rnd.choice(["Periodic service: oil & filter change",
                                                                     "Periodic service: brake check, fluids top-up",
                                                                     "Scheduled service and wheel alignment"]),
                               "cost": cost})
                    mcount += 1
                    last = d
                d += timedelta(days=interval + rnd.randint(-10, 15))
            if last:
                c.execute(text("UPDATE vehicles SET last_service_date=:l, next_service_due=:n WHERE vehicle_id=:v"),
                          {"l": last, "n": last + timedelta(days=interval), "v": vid})
        for vid, when, notes, rid in damage_rentals:
            d = when + timedelta(days=1)
            if d < t and _free(c, vid, d):
                c.execute(text("""INSERT INTO maintenance (vehicle_id, service_date, completion_date, description, cost,
                                  status, issue_type) VALUES (:v,:d,:d,:desc,:cost,'completed','damage')"""),
                          {"v": vid, "d": d, "desc": f"Repair after rental #{rid}: {notes}", "cost": rnd.randint(2500, 18000)})
                mcount += 1
        for vid, desc, cost in ((11, "Clutch plate replacement", 14500), (17, "AC compressor repair", 9800)):
            d = t - timedelta(days=rnd.randint(40, 120))
            if _free(c, vid, d):
                c.execute(text("""INSERT INTO maintenance (vehicle_id, service_date, completion_date, description, cost,
                                  status, issue_type) VALUES (:v,:d,:d,:desc,:cost,'completed','repair')"""),
                          {"v": vid, "d": d, "desc": desc, "cost": cost})
                mcount += 1
        # one vehicle in the workshop right now + one scheduled service
        for vid, status, desc, offset in ((9, "in_progress", "Suspension noise inspection and bush replacement", 0),
                                          (24, "scheduled", "Periodic service: chain & brake pads", 6)):
            d = t + timedelta(days=offset)
            if _free(c, vid, d, d + timedelta(days=1)):
                c.execute(text("""INSERT INTO maintenance (vehicle_id, service_date, completion_date, description, cost,
                                  status, issue_type) VALUES (:v,:d,:e,:desc,:cost,:st,:it)"""),
                          {"v": vid, "d": d, "e": d + timedelta(days=1), "desc": desc, "cost": 4200 if vid == 9 else 1200,
                           "st": status, "it": "repair" if vid == 9 else "service"})
                mcount += 1
        # derive today's availability status
        c.exec_driver_sql("""
            UPDATE vehicles v SET availability_status = CASE
              WHEN EXISTS (SELECT 1 FROM maintenance m WHERE m.vehicle_id = v.vehicle_id
                           AND m.status IN ('scheduled','in_progress') AND m.service_date <= CURRENT_DATE
                           AND COALESCE(m.completion_date, m.service_date) >= CURRENT_DATE) THEN 'Under Maintenance'
              WHEN EXISTS (SELECT 1 FROM rentals r WHERE r.vehicle_id = v.vehicle_id AND r.status = 'ongoing') THEN 'Rented'
              ELSE 'Available' END""")
        print(f"seeded: 45 customers, {len(vr)} vehicles, {sum(stats.values())} rentals {stats}, {mcount} maintenance records")


def _free(c, vid: int, d: date, e: date | None = None) -> bool:
    return not c.execute(text("""SELECT 1 FROM rentals WHERE vehicle_id=:v AND status <> 'cancelled'
                                 AND rental_date <= :e AND COALESCE(actual_return_date, return_date) >= :d LIMIT 1"""),
                         {"v": vid, "d": d, "e": e or d}).first()


def _pay(c, rid: int, amount: float, method: str, status: str, when: date) -> None:
    if amount <= 0:
        return
    ref = f"SIM-{method.upper()}-" + "".join(rnd.choice("ABCDEFGHJKLMNPQRSTUVWXYZ23456789") for _ in range(8))
    c.execute(text("""INSERT INTO payments (rental_id, amount, payment_date, payment_method, payment_status, transaction_ref)
                      VALUES (:r,:a,:d,:m,:s,:ref)"""),
              {"r": rid, "a": amount, "d": when, "m": method, "s": status, "ref": ref})


if __name__ == "__main__":
    main(reset="--reset" in sys.argv)
