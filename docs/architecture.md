# Architecture

See `diagrams.md` for the diagrams (3-tier, ER, class, sequence, use case).

## Tiers
| Tier | Technology | Responsibility | Never does |
|---|---|---|---|
| 1 Presentation | React + Vite + TS (Vercel); Python CLI | UI, forms, charts, calls `VITE_API_URL` | Hold secrets, run SQL, compute prices |
| 2 Application | FastAPI + Pydantic + SQLAlchemy Core (Render) | Auth, validation, business rules, transactions, AI orchestration | Render UI |
| 3 Data | Supabase PostgreSQL 15+ | Storage, FKs, CHECKs, exclusion constraint, indexes | Accept connections from browsers |

## Backend layout (`backend/app`)
```
main.py              app, CORS, routers, JSON error handlers
core/                config (env), database (engine + transaction()), security (bcrypt, JWT), errors
middleware/          get_current_admin / get_current_customer (JWT role guards), rate limiter
api/routes/          thin HTTP handlers: auth, vehicles, customers, rentals, payments, maintenance, reports, ai, portal (customer self-service)
schemas/             Pydantic request/response + AI contracts
services/            rental_service, billing_service, availability_service, fleet_service, report_service, auth_service, portal_service
repositories/        the only SQL: vehicle, customer, rental, payment, maintenance, report, admin
ai/                  llm_client, smart_search, recommendation, pricing, business_insights, rental_assistant, date_resolver
```

## Key decisions
- **Two roles, one login.** The JWT carries `admin` or `customer`. Portal routes take the customer ID only from the token.
- **SQL in repositories, transactions in services.** One business operation = one `transaction()`.
- **Availability is derived** from bookings and maintenance for the requested dates. `vehicles.availability_status` is a cache for "today", recomputed after each change.
- **Inclusive date ranges** (`'[]'`): the return day is blocked for handover and cleaning; billing is `max(1, return − start)` days.
- **Deterministic numbers, LLM words.** AI explanations never change a computed number.
- **Session pooler URL** for Supabase (IPv4); `pool_pre_ping` survives idle disconnects.
