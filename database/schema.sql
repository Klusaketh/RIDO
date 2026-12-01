-- Vehicle Rental Management System: PostgreSQL / Supabase schema
CREATE EXTENSION IF NOT EXISTS btree_gist;

DROP TABLE IF EXISTS payments, maintenance, rentals, vehicles, customers, admins CASCADE;

CREATE TABLE admins (
  admin_id      INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  email         TEXT NOT NULL UNIQUE,
  password_hash TEXT NOT NULL,
  created_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE customers (
  customer_id    INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  name           TEXT NOT NULL,
  email          TEXT NOT NULL UNIQUE,
  phone          TEXT NOT NULL,
  driver_license TEXT NOT NULL UNIQUE,
  address        TEXT NOT NULL,
  created_at     TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE vehicles (
  vehicle_id          INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  plate_number        TEXT NOT NULL UNIQUE,
  model               TEXT NOT NULL,
  brand               TEXT NOT NULL,
  type                TEXT NOT NULL CHECK (type IN ('Hatchback','Sedan','SUV','MUV','Bike','Scooter','Luxury')),
  rental_rate         NUMERIC(10,2) NOT NULL CHECK (rental_rate > 0),
  transmission        TEXT NOT NULL CHECK (transmission IN ('Manual','Automatic')),
  seating_capacity    INT NOT NULL CHECK (seating_capacity > 0),
  fuel_type           TEXT NOT NULL DEFAULT 'Petrol',
  availability_status TEXT NOT NULL DEFAULT 'Available' CHECK (availability_status IN ('Available','Rented','Under Maintenance')),
  last_service_date   DATE,
  next_service_due    DATE,
  created_at          TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE rentals (
  rental_id          INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  customer_id        INT NOT NULL REFERENCES customers(customer_id) ON DELETE RESTRICT,
  vehicle_id         INT NOT NULL REFERENCES vehicles(vehicle_id) ON DELETE RESTRICT,
  rental_date        DATE NOT NULL,
  return_date        DATE NOT NULL,
  actual_return_date DATE,
  total_amount       NUMERIC(12,2) NOT NULL CHECK (total_amount >= 0),
  late_fee           NUMERIC(12,2) NOT NULL DEFAULT 0 CHECK (late_fee >= 0),
  status             TEXT NOT NULL DEFAULT 'reserved' CHECK (status IN ('reserved','ongoing','completed','cancelled')),
  damage_reported    BOOLEAN NOT NULL DEFAULT FALSE,
  damage_notes       TEXT,
  created_at         TIMESTAMPTZ NOT NULL DEFAULT now(),
  CHECK (return_date >= rental_date),
  -- DB-level double booking guard: no two active rentals of a vehicle may overlap
  CONSTRAINT no_overlapping_rentals EXCLUDE USING gist (
    vehicle_id WITH =,
    daterange(rental_date, return_date, '[]') WITH &&
  ) WHERE (status IN ('reserved','ongoing'))
);

CREATE TABLE payments (
  payment_id      INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  rental_id       INT NOT NULL REFERENCES rentals(rental_id) ON DELETE CASCADE,
  amount          NUMERIC(12,2) NOT NULL CHECK (amount > 0),
  payment_date    DATE NOT NULL DEFAULT CURRENT_DATE,
  payment_method  TEXT NOT NULL CHECK (payment_method IN ('Cash','Card','UPI')),
  payment_status  TEXT NOT NULL DEFAULT 'paid' CHECK (payment_status IN ('paid','pending','refunded')),
  transaction_ref TEXT  -- SIMULATED reference; no real gateway is called
);

CREATE TABLE maintenance (
  maintenance_id INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  vehicle_id     INT NOT NULL REFERENCES vehicles(vehicle_id) ON DELETE CASCADE,
  service_date   DATE NOT NULL,
  description    TEXT NOT NULL,
  cost           NUMERIC(12,2) NOT NULL DEFAULT 0 CHECK (cost >= 0),
  status         TEXT NOT NULL DEFAULT 'completed' CHECK (status IN ('scheduled','in_progress','completed')),
  issue_type     TEXT NOT NULL DEFAULT 'service' CHECK (issue_type IN ('service','repair','damage')),
  created_at     TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX idx_rentals_customer ON rentals(customer_id);
CREATE INDEX idx_rentals_vehicle  ON rentals(vehicle_id);
CREATE INDEX idx_rentals_status   ON rentals(status);
CREATE INDEX idx_rentals_date     ON rentals(rental_date);
CREATE INDEX idx_payments_rental  ON payments(rental_id);
CREATE INDEX idx_maint_vehicle    ON maintenance(vehicle_id);
CREATE INDEX idx_vehicles_type    ON vehicles(type);

-- Row Level Security: Supabase exposes the public schema through its REST API.
-- Enabling RLS with no policies denies that path entirely; the application tier connects with a
-- privileged database role (which bypasses RLS), so ALL data access goes through the FastAPI backend.
ALTER TABLE admins      ENABLE ROW LEVEL SECURITY;
ALTER TABLE customers   ENABLE ROW LEVEL SECURITY;
ALTER TABLE vehicles    ENABLE ROW LEVEL SECURITY;
ALTER TABLE rentals     ENABLE ROW LEVEL SECURITY;
ALTER TABLE payments    ENABLE ROW LEVEL SECURITY;
ALTER TABLE maintenance ENABLE ROW LEVEL SECURITY;
