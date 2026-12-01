# Architecture

The system is a strict **three-tier** application. Each tier is a separate deployable unit and talks only to the next one.

```
 TIER 1  PRESENTATION      React + Vite + TypeScript (Vercel)      also: Python CLI
            │   HTTPS, JSON, JWT bearer token
            ▼
 TIER 2  APPLICATION       FastAPI (Render)
            routes → dependencies (JWT, validation) → services → repositories
                                   └── ai/ services ──► Gemini API (key only here)
            │   SQL over TLS (SQLAlchemy / psycopg 3)
            ▼
 TIER 3  DATA              Supabase PostgreSQL
            tables · foreign keys · CHECK constraints · EXCLUDE constraint · indexes · RLS
```

## Rules the code enforces

| Rule | How |
|---|---|
| Browser never talks to the database | The frontend has no database client; it only knows `VITE_API_URL`. Supabase RLS is enabled with no policies, so even the public Supabase REST endpoint returns nothing. |
| No secrets in the browser | The Gemini key, DB URL and JWT secret exist only in backend environment variables. The built frontend bundle was scanned: none of them are present. |
| Business logic lives in the application tier | Cost calculation, availability, late fees, scoring and pricing are in `backend/app/services` and `backend/app/ai`. React only formats what the API returns (the booking form's price preview calls `GET /api/rentals/quote`). |
| SQL lives only in repositories | `backend/app/repositories/*` are the only modules that execute SQL. Services and AI modules call repository functions. |
| The LLM never touches the database | The assistant can call four whitelisted tools (search, availability, cost estimate, booking draft). Each is a service function with validated arguments. There is no SQL tool. |
| AI is a component of the application tier | `backend/app/ai/*` are ordinary services behind `/api/ai/*`. |

## Backend layout

```
backend/app/
  main.py                 app, CORS, exception handlers, router registration
  core/                   config (env), database (engine, request transaction), security (JWT, bcrypt), errors, limiter
  api/routes/             controllers: auth, vehicles, customers, rentals, payments, maintenance, reports, ai
  schemas/models.py       Pydantic request validators
  services/               availability, rental (booking/return/cancel), billing (payments/invoice), report
  repositories/           DAO layer: vehicle, customer, rental, payment, maintenance, report, admin
  ai/                     llm_client, nlp_rules, smart_search, recommendation, pricing, business_insights, rental_assistant
```

## Request flow: creating a booking

```mermaid
sequenceDiagram
    actor Admin
    participant UI as React (Tier 1)
    participant API as FastAPI route
    participant Svc as rental_service
    participant Repo as repositories
    participant DB as PostgreSQL (Tier 3)
    Admin->>UI: choose customer, dates, vehicle
    UI->>API: GET /api/rentals/quote?vehicle_id&from&to
    API->>Svc: quote + availability
    Svc->>Repo: conflict_reason (rentals + maintenance)
    Repo->>DB: SELECT ...
    API-->>UI: days, rate, total, available
    Admin->>UI: Confirm booking
    UI->>API: POST /api/rentals  (JWT)
    API->>API: verify JWT, validate body (Pydantic)
    API->>Svc: create_rental
    Svc->>DB: BEGIN; SELECT vehicle FOR UPDATE
    Svc->>Repo: re-check overlaps and maintenance
    Svc->>DB: INSERT rental (exclusion constraint is the final guard)
    DB-->>Svc: ok / 23P01 exclusion violation
    Svc-->>API: rental or 409 "Vehicle already booked"
    API-->>UI: JSON
    DB-->>DB: COMMIT
```

### Why double booking is impossible
1. **Row lock:** `SELECT … FOR UPDATE` on the vehicle row serialises concurrent bookings of that vehicle.
2. **Application check:** inside the lock the service re-checks real overlapping rentals and maintenance dates. The stored `availability_status` column is never trusted on its own.
3. **Database constraint:** `EXCLUDE USING gist (vehicle_id WITH =, daterange(rental_date, return_date,'[]') WITH &&) WHERE status IN ('reserved','ongoing')`. Even a raw SQL insert that bypasses the service is rejected (there is a test for this, and a test where two simultaneous requests race: exactly one gets 201 and the other 409).

Date ranges are inclusive: the return day is still occupied, so a new rental can start the next day. Billing counts `return_date − rental_date` days (minimum 1).

## ER diagram

```mermaid
erDiagram
    CUSTOMERS ||--o{ RENTALS : makes
    VEHICLES  ||--o{ RENTALS : "is booked in"
    RENTALS   ||--o{ PAYMENTS : "is paid by"
    VEHICLES  ||--o{ MAINTENANCE : "has"
    CUSTOMERS {
        int customer_id PK
        text name
        text email UK
        text phone
        text driver_license UK
        text address
        timestamptz created_at
    }
    VEHICLES {
        int vehicle_id PK
        text plate_number UK
        text brand
        text model
        text type
        numeric rental_rate
        text transmission
        int seating_capacity
        text fuel_type
        text availability_status
        date last_service_date
        date next_service_due
    }
    RENTALS {
        int rental_id PK
        int customer_id FK
        int vehicle_id FK
        date rental_date
        date return_date
        date actual_return_date
        numeric total_amount
        numeric late_fee
        text status
        bool damage_reported
    }
    PAYMENTS {
        int payment_id PK
        int rental_id FK
        numeric amount
        date payment_date
        text payment_method
        text payment_status
        text transaction_ref
    }
    MAINTENANCE {
        int maintenance_id PK
        int vehicle_id FK
        date service_date
        text description
        numeric cost
        text status
        text issue_type
    }
```
An `admins` table (email, bcrypt hash) stores the administrator login.

## Use-case diagram

```mermaid
flowchart LR
    A([Administrator])
    A --> V[Manage vehicles]
    A --> C[Manage customers]
    A --> R[Create / return / cancel rentals]
    A --> P[Record payments, view invoices]
    A --> M[Log maintenance, see service alerts]
    A --> Rep[View reports, export CSV]
    A --> AI[Use AI tools]
    AI --> AI1[Rental assistant chat]
    AI --> AI2[Recommendations]
    AI --> AI3[Smart search]
    AI --> AI4[Pricing suggestions]
    AI --> AI5[Business insights]
```

## Layer / class diagram

```mermaid
classDiagram
    class Route { +validate request +call service }
    class Service { +business rules +transactions }
    class AIService { +parse, score, explain }
    class LLMClient { +try_json() +try_chat() }
    class Repository { +SQL only }
    class PostgreSQL
    Route --> Service
    Route --> AIService
    AIService --> Service
    AIService --> Repository
    AIService --> LLMClient
    Service --> Repository
    Repository --> PostgreSQL
```
(The original document's Section 10 describes CLI → Service → DAO → Database. This implementation keeps that layering and adds a web tier in front; the CLI in `cli/` is still provided and calls the same REST API.)

## AI architecture

```
 user sentence ──► smart_search.parse_query ──► [Gemini → JSON]  or  [rule-based parser]
                                                    │
                                     Pydantic validation (SearchFilters)
                                                    ▼
                                      repository search (SQL, real availability)
```
Every AI feature follows the same pattern: **deterministic logic computes the answer from database data; the LLM only understands language or phrases an explanation; every LLM output is schema-validated; if the LLM is unavailable the deterministic result is returned and the UI says "rule-based mode".**
