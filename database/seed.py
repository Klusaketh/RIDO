"""Seed realistic demo data. Usage:  python database/seed.py [--reset]

--reset  re-applies schema.sql (drops all data) before seeding.
Without it the script is idempotent: it only (re)creates the admin if data already exists.
"""
import random
import sys
import uuid
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))

from sqlalchemy import text  # noqa: E402
from app.core.config import get_settings  # noqa: E402
from app.core.database import get_engine  # noqa: E402
from app.core.security import hash_password  # noqa: E402
from app.repositories import admin_repository, vehicle_repository  # noqa: E402

random.seed(42)
TODAY = date.today()

VEHICLES = [  # brand, model, type, rate, transmission, seats, fuel, popularity
    ("Maruti", "Swift", "Hatchback", 1400, "Manual", 5, "Petrol", 1.6), ("Hyundai", "i20", "Hatchback", 1500, "Manual", 5, "Petrol", 1.0),
    ("Tata", "Tiago", "Hatchback", 1200, "Manual", 5, "Petrol", 0.9), ("Maruti", "Baleno", "Hatchback", 1500, "Automatic", 5, "Petrol", 1.1),
    ("Tata", "Altroz", "Hatchback", 1450, "Manual", 5, "Diesel", 0.7), ("Renault", "Kwid", "Hatchback", 1000, "Manual", 5, "Petrol", 0.4),
    ("Honda", "City", "Sedan", 2200, "Automatic", 5, "Petrol", 1.2), ("Hyundai", "Verna", "Sedan", 2100, "Automatic", 5, "Petrol", 0.5),
    ("Maruti", "Ciaz", "Sedan", 1900, "Manual", 5, "Petrol", 0.8), ("Skoda", "Slavia", "Sedan", 2400, "Automatic", 5, "Petrol", 0.7),
    ("Volkswagen", "Virtus", "Sedan", 2500, "Automatic", 5, "Petrol", 0.6),
    ("Hyundai", "Creta", "SUV", 2800, "Automatic", 5, "Diesel", 1.7), ("Kia", "Seltos", "SUV", 2900, "Automatic", 5, "Petrol", 1.2),
    ("Mahindra", "XUV700", "SUV", 3800, "Automatic", 7, "Diesel", 1.1), ("Tata", "Nexon EV", "SUV", 2700, "Automatic", 5, "Electric", 1.0),
    ("Mahindra", "Thar", "SUV", 3200, "Manual", 4, "Diesel", 1.6), ("Tata", "Harrier", "SUV", 3500, "Automatic", 5, "Diesel", 0.6),
    ("Maruti", "Brezza", "SUV", 2300, "Manual", 5, "Petrol", 0.9),
    ("Toyota", "Innova Crysta", "MUV", 3500, "Manual", 7, "Diesel", 1.7), ("Maruti", "Ertiga", "MUV", 2400, "Manual", 7, "Petrol", 1.1),
    ("Kia", "Carens", "MUV", 2700, "Automatic", 7, "Petrol", 0.8), ("Toyota", "Innova Hycross", "MUV", 4200, "Automatic", 7, "Hybrid", 0.9),
    ("Royal Enfield", "Classic 350", "Bike", 900, "Manual", 2, "Petrol", 1.5), ("Bajaj", "Pulsar 150", "Bike", 600, "Manual", 2, "Petrol", 1.0),
    ("KTM", "Duke 390", "Bike", 1200, "Manual", 2, "Petrol", 0.7), ("Hero", "Splendor", "Bike", 400, "Manual", 2, "Petrol", 0.6),
    ("Honda", "Activa", "Scooter", 450, "Automatic", 2, "Petrol", 1.5), ("TVS", "Jupiter", "Scooter", 450, "Automatic", 2, "Petrol", 1.0),
    ("Ather", "450X", "Scooter", 600, "Automatic", 2, "Electric", 0.7),
    ("BMW", "3 Series", "Luxury", 7500, "Automatic", 5, "Petrol", 0.35), ("Mercedes-Benz", "C-Class", "Luxury", 8500, "Automatic", 5, "Petrol", 0.3),
]
FIRST = ["Aarav", "Vihaan", "Aditya", "Sai", "Arjun", "Rohan", "Karthik", "Rahul", "Vikram", "Ananya", "Priya", "Sneha", "Divya",
         "Kavya", "Meera", "Pooja", "Neha", "Ishita", "Harsha", "Naveen", "Suresh", "Ramesh", "Lakshmi", "Swathi", "Deepak", "Manoj"]
LAST = ["Reddy", "Sharma", "Kumar", "Naidu", "Rao", "Patel", "Singh", "Iyer", "Gupta", "Verma", "Nair", "Menon", "Joshi", "Das", "Chowdary"]
AREAS = ["Banjara Hills, Hyderabad", "Madhapur, Hyderabad", "Gachibowli, Hyderabad", "Indiranagar, Bengaluru", "Koramangala, Bengaluru",
         "Andheri West, Mumbai", "Bandra, Mumbai", "T. Nagar, Chennai", "Benz Circle, Vijayawada", "MVP Colony, Visakhapatnam",
         "Kothrud, Pune", "Salt Lake, Kolkata"]
STATES = ["TS", "KA", "MH", "AP", "TN"]
DAMAGE_NOTES = ["Front bumper scratch", "Rear light cracked", "Side mirror broken", "Dent on left door", "Interior stain on seat"]
SERVICE_NOTES = ["Periodic service and oil change", "Brake pad replacement", "Tyre rotation and alignment", "Battery check and coolant top-up",
                 "Full inspection and filter replacement"]


def money(x):
    return round(x, 2)


def seed(conn):
    # --- customers
    customers = []
    used = set()
    for i in range(120):
        while True:
            f, l = random.choice(FIRST), random.choice(LAST)
            if (f, l) not in used:
                used.add((f, l)); break
        created = TODAY - timedelta(days=random.randint(40, 420)) if i < 112 else TODAY - timedelta(days=random.randint(1, 25))
        row = conn.execute(text("""INSERT INTO customers(name,email,phone,driver_license,address,created_at)
            VALUES(:n,:e,:p,:d,:a,:c) RETURNING customer_id"""),
            dict(n=f"{f} {l}", e=f"{f.lower()}.{l.lower()}{i}@example.com", p=f"9{random.randint(100000000, 999999999)}",
                 d=f"{random.choice(STATES)}{random.randint(10, 99)}{random.randint(2012, 2024)}{random.randint(1000000, 9999999)}",
                 a=f"{random.randint(1, 120)}, {random.choice(AREAS)}", c=created)).scalar()
        customers.append(row)
    heavy = customers[:6]  # a few loyal customers
    cust_weights = [6 if cid in heavy else 1 for cid in customers]
    risky = set(random.sample(customers, 8))  # customers who tend to return late / pay late

    # --- vehicles
    vehicles = []
    for i, (brand, model, typ, rate, tr, seats, fuel, pop) in enumerate(VEHICLES):
        plate = f"{random.choice(STATES)}{random.randint(1, 38):02d}{random.choice('ABCDEFGHJKLMNPRSTUVWXYZ')}{random.choice('ABCDEFGHJKLMNPRSTUVWXYZ')}{1000 + i * 37}"
        vid = conn.execute(text("""INSERT INTO vehicles(plate_number,model,brand,type,rental_rate,transmission,seating_capacity,fuel_type,created_at)
            VALUES(:p,:m,:b,:t,:r,:tr,:s,:f,:c) RETURNING vehicle_id"""),
            dict(p=plate, m=model, b=brand, t=typ, r=rate, tr=tr, s=seats, f=fuel, c=TODAY - timedelta(days=400))).scalar()
        vehicles.append(dict(id=vid, rate=rate, type=typ, pop=pop))

    # --- rentals + payments
    start_day = TODAY - timedelta(days=365)
    overdue_budget = 2
    for v in vehicles:
        cursor = start_day + timedelta(days=random.randint(0, 10))
        short = v["type"] in ("Bike", "Scooter")
        while True:
            season = 0.6 if cursor.month in (10, 11, 12, 5, 6) else 1.0
            gap = int(random.randint(2, 18) / v["pop"] * season)
            s = cursor + timedelta(days=gap)
            if s > TODAY + timedelta(days=21):
                break
            dur = random.choice([1, 1, 2, 2, 3, 3, 4, 5, 7]) if short else random.choice([1, 2, 2, 3, 3, 4, 5, 7, 10])
            e = s + timedelta(days=dur)
            cust = random.choices(customers, weights=cust_weights)[0]
            total = money(v["rate"] * max(dur, 1))
            actual = late_fee = None
            damage = False
            notes = None
            if s > TODAY:
                status = "reserved"
            elif e >= TODAY:
                status = "ongoing"
            elif overdue_budget > 0 and 1 <= (TODAY - e).days <= 3 and random.random() < 0.4:
                status = "ongoing"; overdue_budget -= 1
            else:
                status = "cancelled" if random.random() < 0.07 else "completed"
            late_fee_amt = 0.0
            if status == "completed":
                late_p = 0.45 if cust in risky else 0.09
                late_days = random.randint(1, 3) if random.random() < late_p else 0
                actual = e + timedelta(days=late_days)
                late_fee_amt = money(late_days * v["rate"])
                damage = random.random() < (0.12 if cust in risky else 0.035)
                notes = random.choice(DAMAGE_NOTES) if damage else None
                cursor = actual + timedelta(days=1)
            else:
                cursor = e + timedelta(days=1)
            rid = conn.execute(text("""INSERT INTO rentals(customer_id,vehicle_id,rental_date,return_date,actual_return_date,total_amount,
                late_fee,status,damage_reported,damage_notes,created_at) VALUES(:c,:v,:s,:e,:a,:t,:l,:st,:d,:n,:cr) RETURNING rental_id"""),
                dict(c=cust, v=v["id"], s=s, e=e, a=actual, t=total, l=late_fee_amt, st=status, d=damage, n=notes,
                     cr=s - timedelta(days=random.randint(0, 6)))).scalar()
            due = total + late_fee_amt
            pays = []
            r = random.random()
            if status == "completed":
                unpaid_p = 0.30 if cust in risky else 0.05
                if r < unpaid_p:
                    pays = []
                elif r < unpaid_p + 0.07:
                    pays = [(money(due * random.choice([0.5, 0.6, 0.75])), s)]
                elif random.random() < 0.4:
                    adv = money(due * 0.4); pays = [(adv, s), (money(due - adv), actual)]
                else:
                    pays = [(money(due), s)]
            elif status == "ongoing" and random.random() < 0.7:
                pays = [(money(due * 0.4), s)] if s <= TODAY else []
            elif status == "reserved" and random.random() < 0.4:
                pays = [(money(due * 0.3), TODAY - timedelta(days=random.randint(0, 3)))]
            for amount, pdate in pays:
                if amount <= 0 or pdate > TODAY:
                    continue
                conn.execute(text("""INSERT INTO payments(rental_id,amount,payment_date,payment_method,payment_status,transaction_ref)
                    VALUES(:r,:a,:d,:m,'paid',:t)"""),
                    dict(r=rid, a=amount, d=pdate, m=random.choices(["UPI", "Card", "Cash"], [50, 30, 20])[0],
                         t="SIM-" + uuid.uuid4().hex[:10].upper()))
            if damage:
                cost = random.choice([2500, 4000, 6500, 9000, 14000])
                conn.execute(text("""INSERT INTO maintenance(vehicle_id,service_date,description,cost,status,issue_type)
                    VALUES(:v,:d,:t,:c,'completed','damage')"""),
                    dict(v=v["id"], d=min(actual + timedelta(days=2), TODAY), t=f"Damage repair after rental #{rid}: {notes}", c=cost))

    # --- routine maintenance history
    stale = set(random.sample([v["id"] for v in vehicles], 7))  # vehicles overdue for service
    for v in vehicles:
        last = TODAY - timedelta(days=random.randint(115, 200) if v["id"] in stale else random.randint(8, 80))
        d = last
        for k in range(random.randint(2, 4)):
            conn.execute(text("""INSERT INTO maintenance(vehicle_id,service_date,description,cost,status,issue_type)
                VALUES(:v,:d,:t,:c,'completed',:i)"""),
                dict(v=v["id"], d=d, t=random.choice(SERVICE_NOTES), c=random.choice([1500, 2200, 3100, 4500, 6000]), i="service"))
            d -= timedelta(days=random.randint(85, 125))
        if random.random() < 0.25:
            conn.execute(text("""INSERT INTO maintenance(vehicle_id,service_date,description,cost,status,issue_type)
                VALUES(:v,:d,'Clutch / suspension repair',:c,'completed','repair')"""),
                dict(v=v["id"], d=TODAY - timedelta(days=random.randint(20, 250)), c=random.choice([5500, 8200, 12500, 18000])))

    # --- current maintenance: 2 in-progress, 3 scheduled (only on vehicles with no conflicting rentals)
    def free_for(vid, d1, d2):
        return conn.execute(text("""SELECT NOT EXISTS (SELECT 1 FROM rentals WHERE vehicle_id=:v AND status IN ('reserved','ongoing')
            AND rental_date <= :t AND return_date >= :f)"""), dict(v=vid, f=d1, t=d2)).scalar()
    picks = random.sample(vehicles, len(vehicles))
    n_prog = n_sched = 0
    for v in picks:
        if n_prog < 2 and free_for(v["id"], TODAY - timedelta(days=2), TODAY + timedelta(days=3)):
            conn.execute(text("""INSERT INTO maintenance(vehicle_id,service_date,description,cost,status,issue_type)
                VALUES(:v,:d,'Engine diagnostics and brake overhaul',:c,'in_progress','repair')"""),
                dict(v=v["id"], d=TODAY, c=random.choice([7500, 11000])))
            n_prog += 1
        elif n_sched < 3 and free_for(v["id"], TODAY + timedelta(days=5), TODAY + timedelta(days=14)):
            conn.execute(text("""INSERT INTO maintenance(vehicle_id,service_date,description,cost,status,issue_type)
                VALUES(:v,:d,'Scheduled periodic service',:c,'scheduled','service')"""),
                dict(v=v["id"], d=TODAY + timedelta(days=random.randint(5, 14)), c=3000))
            n_sched += 1
    for v in vehicles:
        vehicle_repository.refresh_service_dates(conn, v["id"])
    vehicle_repository.sync_status(conn)


def main():
    reset = "--reset" in sys.argv
    s = get_settings()
    msg = ""
    with get_engine().begin() as conn:
        if reset:
            conn.execute(text((ROOT / "database" / "schema.sql").read_text()))
        have = conn.execute(text("SELECT count(*) FROM vehicles")).scalar()
        if have:
            msg = f"Data already present ({have} vehicles); skipping demo data. Use --reset to rebuild."
        else:
            seed(conn)
            msg = "Demo data seeded."
        admin_repository.upsert(conn, s.ADMIN_EMAIL, hash_password(s.ADMIN_PASSWORD))
        counts = {t: conn.execute(text(f"SELECT count(*) FROM {t}")).scalar()
                  for t in ("customers", "vehicles", "rentals", "payments", "maintenance", "admins")}
    # print only after the transaction has committed
    print(msg)
    for t, n in counts.items():
        print(f"  {t:12s} {n}")
    print(f"Admin login: {s.ADMIN_EMAIL}")


if __name__ == "__main__":
    main()
