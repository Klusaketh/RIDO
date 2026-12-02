-- =====================================================================
-- Vehicle Rental Management System — Tier 3 (Data Layer)
-- Target: Supabase PostgreSQL (PostgreSQL 15+)
-- Entities from the project document: Customers, Vehicles, Rentals,
-- Payments, Maintenance  (+ admins for authentication)
-- Safe to run more than once (IF NOT EXISTS everywhere).
-- =====================================================================

CREATE EXTENSION IF NOT EXISTS btree_gist;   -- lets "vehicle_id WITH =" live inside a GiST exclusion constraint

-- ---------------------------------------------------------------------
-- Customers
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS customers (
    customer_id     INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name            VARCHAR(120) NOT NULL,
    email           VARCHAR(160) NOT NULL UNIQUE,
    phone           VARCHAR(20)  NOT NULL,
    driver_license  VARCHAR(30)  NOT NULL UNIQUE,
    address         TEXT,
    created_at      TIMESTAMPTZ  NOT NULL DEFAULT now()
);

-- ---------------------------------------------------------------------
-- Vehicles
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS vehicles (
    vehicle_id          INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    plate_number        VARCHAR(20)  NOT NULL UNIQUE,
    model               VARCHAR(80)  NOT NULL,
    brand               VARCHAR(60)  NOT NULL,
    type                VARCHAR(20)  NOT NULL
                        CHECK (type IN ('Hatchback','Sedan','SUV','MUV','Bike','Scooter','Luxury')),
    rental_rate         NUMERIC(10,2) NOT NULL CHECK (rental_rate > 0),          -- INR per day
    transmission        VARCHAR(10)  NOT NULL CHECK (transmission IN ('Manual','Automatic')),
    seating_capacity    SMALLINT     NOT NULL CHECK (seating_capacity > 0),
    fuel_type           VARCHAR(12)  NOT NULL DEFAULT 'Petrol'
                        CHECK (fuel_type IN ('Petrol','Diesel','CNG','Electric','Hybrid')),
    availability_status VARCHAR(20)  NOT NULL DEFAULT 'Available'
                        CHECK (availability_status IN ('Available','Rented','Under Maintenance')),
    last_service_date   DATE,
    next_service_due    DATE,
    created_at          TIMESTAMPTZ  NOT NULL DEFAULT now()
);

-- ---------------------------------------------------------------------
-- Rentals
-- rental_date / return_date are the booked (scheduled) period, inclusive.
-- actual_return_date is filled when the vehicle comes back.
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS rentals (
    rental_id           INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    customer_id         INTEGER NOT NULL REFERENCES customers(customer_id) ON DELETE RESTRICT,
    vehicle_id          INTEGER NOT NULL REFERENCES vehicles(vehicle_id)   ON DELETE RESTRICT,
    rental_date         DATE    NOT NULL,
    return_date         DATE    NOT NULL,
    actual_return_date  DATE,
    total_amount        NUMERIC(12,2) NOT NULL CHECK (total_amount >= 0),
    late_fee            NUMERIC(12,2) NOT NULL DEFAULT 0 CHECK (late_fee >= 0),
    status              VARCHAR(12) NOT NULL DEFAULT 'reserved'
                        CHECK (status IN ('reserved','ongoing','completed','cancelled')),
    damage_reported     BOOLEAN NOT NULL DEFAULT FALSE,
    damage_notes        TEXT,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT rentals_dates_valid CHECK (return_date >= rental_date),
    CONSTRAINT rentals_actual_return_valid CHECK (actual_return_date IS NULL OR actual_return_date >= rental_date)
);

-- THE DOUBLE-BOOKING GUARD -------------------------------------------
-- The database itself refuses two active bookings of the same vehicle
-- whose date ranges overlap, even if two API requests race each other.
DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'rentals_no_overlap') THEN
        ALTER TABLE rentals ADD CONSTRAINT rentals_no_overlap
            EXCLUDE USING gist (
                vehicle_id WITH =,
                daterange(rental_date, return_date, '[]') WITH &&
            ) WHERE (status IN ('reserved','ongoing'));
    END IF;
END $$;

-- ---------------------------------------------------------------------
-- Payments  (simulated — no real money moves)
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS payments (
    payment_id      INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    rental_id       INTEGER NOT NULL REFERENCES rentals(rental_id) ON DELETE RESTRICT,
    amount          NUMERIC(12,2) NOT NULL CHECK (amount > 0),
    payment_date    TIMESTAMPTZ NOT NULL DEFAULT now(),
    payment_method  VARCHAR(10) NOT NULL CHECK (payment_method IN ('Cash','Card','UPI')),
    payment_status  VARCHAR(10) NOT NULL DEFAULT 'paid'
                    CHECK (payment_status IN ('paid','pending','refunded')),
    transaction_ref VARCHAR(40) NOT NULL   -- SIMULATED reference, e.g. SIM-UPI-8F3K2Q
);

-- ---------------------------------------------------------------------
-- Maintenance
-- A scheduled / in_progress record blocks bookings from service_date
-- to completion_date (or just service_date when completion is unknown).
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS maintenance (
    maintenance_id  INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    vehicle_id      INTEGER NOT NULL REFERENCES vehicles(vehicle_id) ON DELETE CASCADE,
    service_date    DATE NOT NULL,
    completion_date DATE,
    description     TEXT NOT NULL,
    cost            NUMERIC(12,2) NOT NULL DEFAULT 0 CHECK (cost >= 0),
    status          VARCHAR(12) NOT NULL DEFAULT 'scheduled'
                    CHECK (status IN ('scheduled','in_progress','completed')),
    issue_type      VARCHAR(10) NOT NULL DEFAULT 'service'
                    CHECK (issue_type IN ('service','repair','damage')),
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT maintenance_dates_valid CHECK (completion_date IS NULL OR completion_date >= service_date)
);

-- ---------------------------------------------------------------------
-- Admins (authentication)
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS admins (
    admin_id      INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    email         VARCHAR(160) NOT NULL UNIQUE,
    password_hash VARCHAR(200) NOT NULL,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- ---------------------------------------------------------------------
-- Customer logins (self-service portal). Kept apart from customers so a
-- password hash can never appear in customer lists, invoices or exports.
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS customer_accounts (
    customer_id   INTEGER PRIMARY KEY REFERENCES customers(customer_id) ON DELETE CASCADE,
    password_hash VARCHAR(200) NOT NULL,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- ---------------------------------------------------------------------
-- Indexes
-- ---------------------------------------------------------------------
CREATE INDEX IF NOT EXISTS idx_rentals_customer     ON rentals(customer_id);
CREATE INDEX IF NOT EXISTS idx_rentals_vehicle      ON rentals(vehicle_id);
CREATE INDEX IF NOT EXISTS idx_rentals_status       ON rentals(status);
CREATE INDEX IF NOT EXISTS idx_rentals_rental_date  ON rentals(rental_date);
CREATE INDEX IF NOT EXISTS idx_payments_rental      ON payments(rental_id);
CREATE INDEX IF NOT EXISTS idx_payments_date        ON payments(payment_date);
CREATE INDEX IF NOT EXISTS idx_maintenance_vehicle  ON maintenance(vehicle_id);
CREATE INDEX IF NOT EXISTS idx_vehicles_type        ON vehicles(type);

-- Supabase exposes tables in the "public" schema through its auto REST API.
-- This app never uses that API: the browser talks only to our backend.
-- Turning on RLS with no policies makes the auto-API return nothing,
-- while our backend (connecting as the postgres role) is unaffected.
ALTER TABLE customers   ENABLE ROW LEVEL SECURITY;
ALTER TABLE vehicles    ENABLE ROW LEVEL SECURITY;
ALTER TABLE rentals     ENABLE ROW LEVEL SECURITY;
ALTER TABLE payments    ENABLE ROW LEVEL SECURITY;
ALTER TABLE maintenance ENABLE ROW LEVEL SECURITY;
ALTER TABLE admins      ENABLE ROW LEVEL SECURITY;
ALTER TABLE customer_accounts ENABLE ROW LEVEL SECURITY;
