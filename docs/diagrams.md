# System Design Diagrams

These diagrams fill the empty sections **8.1–8.4** (Use Case, ER, Class, Sequence) and **10** (Architecture) of the project document. They're written in Mermaid, which renders on GitHub, in VS Code's Markdown preview, and at https://mermaid.live (paste a diagram and export PNG for slides).

## 8.1 Use Case Diagram

```mermaid
flowchart LR
    Admin((Admin / Rental Staff))
    Customer((Customer))
    Gemini[[Gemini LLM]]
    subgraph RIDO["Vehicle Rental Management System"]
        UC1([Log in])
        UC2([Manage vehicles])
        UC3([Manage customers])
        UC4([Create booking])
        UC5([Check availability])
        UC6([Pick up / Return vehicle])
        UC7([Cancel booking])
        UC8([Record payment - simulated])
        UC9([Generate invoice])
        UC10([Log maintenance])
        UC11([View reports / export CSV])
        UC12([AI rental assistant])
        UC13([AI recommendations])
        UC14([AI smart search])
        UC15([AI pricing suggestions])
        UC16([AI business report])
        UC17([Register account])
        UC18([View own bookings])
    end
    Admin --> UC1 & UC2 & UC3 & UC4 & UC6 & UC7 & UC8 & UC9 & UC10 & UC11
    Admin --> UC12 & UC13 & UC14 & UC15 & UC16
    Customer --> UC17 & UC1 & UC4 & UC7 & UC9 & UC12 & UC13 & UC14 & UC18
    UC4 -. includes .-> UC5
    UC12 -. includes .-> UC5
    UC6 -. extends: late fee / damage .-> UC10
    UC12 & UC13 & UC14 & UC15 & UC16 --- Gemini
```

## 8.2 ER Diagram

```mermaid
erDiagram
    CUSTOMERS ||--o{ RENTALS : books
    CUSTOMERS ||--o| CUSTOMER_ACCOUNTS : "signs in with"
    VEHICLES  ||--o{ RENTALS : "is rented in"
    RENTALS   ||--o{ PAYMENTS : "is paid by"
    VEHICLES  ||--o{ MAINTENANCE : "is serviced in"

    CUSTOMERS {
        int customer_id PK
        varchar name
        varchar email UK
        varchar phone
        varchar driver_license UK
        text address
        timestamptz created_at
    }
    CUSTOMER_ACCOUNTS {
        int customer_id PK, FK
        varchar password_hash "bcrypt"
        timestamptz created_at
    }
    VEHICLES {
        int vehicle_id PK
        varchar plate_number UK
        varchar brand
        varchar model
        varchar type "Hatchback|Sedan|SUV|MUV|Bike|Scooter|Luxury"
        numeric rental_rate "INR/day > 0"
        varchar transmission
        smallint seating_capacity
        varchar fuel_type
        varchar availability_status "derived cache"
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
        varchar status "reserved|ongoing|completed|cancelled"
        bool damage_reported
        text damage_notes
    }
    PAYMENTS {
        int payment_id PK
        int rental_id FK
        numeric amount "> 0"
        timestamptz payment_date
        varchar payment_method "Cash|Card|UPI"
        varchar payment_status "paid|pending|refunded"
        varchar transaction_ref "SIM-..."
    }
    MAINTENANCE {
        int maintenance_id PK
        int vehicle_id FK
        date service_date
        date completion_date
        text description
        numeric cost
        varchar status "scheduled|in_progress|completed"
        varchar issue_type "service|repair|damage"
    }
```

The `rentals` table has an **exclusion constraint**:
`EXCLUDE USING gist (vehicle_id WITH =, daterange(rental_date, return_date, '[]') WITH &&) WHERE status IN ('reserved','ongoing')`.
It stops two active bookings of the same vehicle from overlapping, and it's enforced inside the database itself.

## 8.3 Class Diagram (backend layers)

```mermaid
classDiagram
    direction LR
    class RentalsRouter {
        +POST /rentals
        +POST /rentals/id/return
        +POST /rentals/id/cancel
        +GET /rentals/id/invoice
    }
    class RentalService {
        +create_booking(RentalCreate)
        +start_rental(id)
        +return_vehicle(id, ReturnRequest)
        +cancel(id)
    }
    class AvailabilityService {
        +conflicts(conn, vehicle, start, end)
        +recompute_status(conn, vehicle)
        +search(start, end, filters)
    }
    class BillingService {
        +rental_days(start, end)
        +quote(rate, start, end)
        +late_fee(rate, due, actual)
        +record_payment(PaymentCreate)
        +invoice(id)
    }
    class RentalRepository {
        +insert()
        +lock()
        +overlapping()
        +complete()
    }
    class VehicleRepository {
        +get(for_update)
        +search_free()
        +set_status()
    }
    class MaintenanceRepository {
        +overlapping()
        +create()
    }
    class PaymentRepository {
        +insert()
        +sum_paid()
        +refund_all()
    }
    class LLMClient {
        +generate_json(schema)
        +generate_with_tools(tools)
        +available bool
    }
    class RentalAssistant {
        +chat(ChatRequest)
    }
    class SmartSearch {
        +parse()
        +rule_parse()
        +run_filters()
    }
    class Recommendation {
        +score_vehicle()
        +recommend()
    }
    class Pricing {
        +analyse()
        +suggest()
    }
    class BusinessInsights {
        +collect()
        +rule_report()
        +generate()
    }
    RentalsRouter --> RentalService
    RentalService --> AvailabilityService
    RentalService --> BillingService
    RentalService --> RentalRepository
    AvailabilityService --> RentalRepository
    AvailabilityService --> MaintenanceRepository
    AvailabilityService --> VehicleRepository
    BillingService --> PaymentRepository
    RentalAssistant --> SmartSearch
    RentalAssistant --> RentalService
    RentalAssistant --> LLMClient
    SmartSearch --> AvailabilityService
    SmartSearch --> LLMClient
    Recommendation --> AvailabilityService
    Recommendation --> LLMClient
    Pricing --> LLMClient
    BusinessInsights --> LLMClient
```

## 8.4 Sequence Diagram: create a booking (with the double-booking guard)

```mermaid
sequenceDiagram
    autonumber
    actor Staff
    participant UI as React UI (Tier 1)
    participant API as FastAPI route (Tier 2)
    participant SVC as RentalService
    participant AV as AvailabilityService
    participant DB as PostgreSQL (Tier 3)

    Staff->>UI: choose customer, dates, vehicle
    UI->>API: POST /api/rentals (JWT)
    API->>API: verify JWT + Pydantic validation
    API->>SVC: create_booking(data)
    SVC->>DB: BEGIN
    SVC->>DB: SELECT vehicle ... FOR UPDATE (row lock)
    Note over DB: a concurrent booking for the same vehicle waits here
    SVC->>AV: conflicts(vehicle, start, end)
    AV->>DB: overlapping rentals + maintenance
    alt overlap found
        SVC->>DB: ROLLBACK
        API-->>UI: 409 booking_conflict + conflicting dates
    else free
        SVC->>SVC: total = rate x max(1, days)
        SVC->>DB: INSERT rental (exclusion constraint checks again)
        SVC->>DB: COMMIT
        API-->>UI: 201 rental + calculation
    end
    UI-->>Staff: confirmation with the cost formula
```

## 10. Three-tier architecture

```mermaid
flowchart TB
    subgraph T1["TIER 1: Presentation"]
        WEB["React + Vite SPA (Vercel)"]
        CLI["Python CLI (Typer)"]
    end
    subgraph T2["TIER 2: Application / Business Logic (FastAPI on Render)"]
        R["Routes /api/*"] --> MW["Middleware: JWT, rate limit, Pydantic, error handler"]
        MW --> S["Services: rental, billing, availability, report, fleet"]
        MW --> AI["AI services: assistant, recommend, search, pricing, insights"]
        AI --> S
        S --> REPO["Repositories (DAO): the only code that runs SQL"]
        AI --> LLM["llm_client.py: key on the server only"]
    end
    subgraph T3["TIER 3: Data (Supabase PostgreSQL)"]
        DB[("customers, vehicles, rentals, payments, maintenance, admins, customer_accounts + exclusion constraint, FKs, CHECKs")]
    end
    GEM[["Google Gemini API"]]
    WEB -- "HTTPS + JWT (JSON)" --> R
    CLI -- "HTTPS + JWT (JSON)" --> R
    REPO -- "SQL over TLS (pooler)" --> DB
    LLM -- "HTTPS" --> GEM
```

### Request flow
Browser → `VITE_API_URL/api/...` with a JWT → FastAPI checks the token, rate limit and Pydantic schema → the service runs business rules inside a single DB transaction → the repository runs parameterised SQL → JSON comes back. Where the AI endpoints need facts, they call the same services. The LLM receives only aggregated, already-validated data and never sees credentials or SQL.
