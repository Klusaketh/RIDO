# FleetPilot: AI-powered Vehicle Rental Management System

A three-tier web application for managing vehicles, customers, rentals, payments and maintenance, with five AI features that work from the live database. Built from the project document *15. Vehicle Rental System* (guide: Mr. Karunakar Eede).

| Tier | Technology | Where |
|---|---|---|
| 1 Presentation | React 19, Vite, TypeScript, Tailwind CSS, TanStack Query, Recharts, Lucide (shadcn/ui-style components) · plus a Python CLI | `frontend/`, `cli/` |
| 2 Application | Python, FastAPI, Pydantic, SQLAlchemy 2 + psycopg 3, PyJWT + bcrypt, Gemini (`google-genai`) | `backend/` |
| 3 Data | PostgreSQL (Supabase) with constraints, an exclusion constraint against double booking, RLS | `database/` |

The browser never connects to the database and never holds a database or AI key; every operation goes through the API. See `docs/architecture.md` for diagrams and the request flow.

## Features
- **Vehicles, customers, rentals, payments, maintenance**: full CRUD, rental history, availability computed from real bookings and maintenance (not a stored flag), late fees, damage reports, invoices (print / save as PDF), simulated payments (Cash, Card, UPI), service alerts, CSV export.
- **No double bookings**: row lock + availability check + PostgreSQL exclusion constraint.
- **Dashboard and reports**: revenue trend, rentals by type, recent bookings, most rented vehicles, top customers, maintenance spend.
- **5 AI features** (`/ai` page): Rental Assistant (chat with whitelisted tools), Recommendations (transparent 100-point score), Smart Search (sentence → validated filters → real query), Dynamic Pricing (advisory, ±20%, admin applies), Business Insights (report + maintenance-risk indicators + outlook).
  The deterministic logic computes the numbers; the LLM only understands language and phrases explanations; outputs are validated; without an API key or when the provider fails, each feature falls back to rule-based mode and the UI says so. The scoring and outlook are rules/statistics, not machine learning.

## Quick start (local)
Requirements: Python 3.12+, Node 20+, PostgreSQL 14+ with the `btree_gist` extension (included in standard Postgres contrib packages).

```bash
# 1. database
createdb rentaldb
psql rentaldb -f database/schema.sql

# 2. backend
python -m venv .venv && . .venv/bin/activate
pip install -r backend/requirements-dev.txt
cd backend
cp .env.example .env            # edit DATABASE_URL, JWT_SECRET, ADMIN_PASSWORD; add GEMINI_API_KEY if you have one
python ../database/seed.py --reset   # demo data + admin user (wipes existing data)
uvicorn app.main:app --reload   # http://localhost:8000  (Swagger UI at /docs)
```
```bash
# 3. frontend (new terminal)
cd frontend
npm install
npm run dev                     # http://localhost:5173 (proxies /api to localhost:8000)
```
Sign in with the `ADMIN_EMAIL` / `ADMIN_PASSWORD` from your `.env` (defaults: `admin@rental.local` / `Admin@12345`).

CLI:
```bash
python cli/rental_cli.py login
python cli/rental_cli.py ai search "automatic SUV under 3000 for tomorrow"
python cli/rental_cli.py --help
```

## Tests
```bash
cd backend && python -m pytest -q          # 39 tests; creates/uses a separate rentaldb_test database
# browser end-to-end (stack must be running; needs Playwright with Chromium)
BASE_URL=http://127.0.0.1:5173 ADMIN_EMAIL=admin@rental.local ADMIN_PASSWORD=Admin@12345 node e2e/smoke.cjs
```
Set `TEST_DATABASE_URL` if your Postgres credentials differ from the defaults.

## Deploy
`docs/deployment.md`: Supabase → Render (`render.yaml`) → Vercel (`frontend/vercel.json`), with a verification checklist.

## Documentation
`docs/architecture.md` · `docs/api.md` · `docs/deployment.md` · `docs/presentation.md` (script and slides) · `docs/viva.md` · `docs/demo-checklist.md` · `docs/progress.md` (what is verified and what is not)

## Honest limitations
Single administrator role; payments are simulated; the AI provider path (Gemini) needs your API key and has not been exercised with a real key; Supabase/Render/Vercel deployment needs your accounts; the JWT is kept in `localStorage` (httpOnly cookies would be stronger).
