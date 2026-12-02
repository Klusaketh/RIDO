# RIDO: AI-Powered Vehicle Rental Management System

A three-tier web application based on the project document *15. Vehicle Rental System* (Guide: Mr. Karunakar Eede). It covers the document's five modules (Vehicles, Customers, Rentals, Payments, Maintenance) plus reports and five AI features.

```
Tier 1  React + Vite (Vercel)  ·  Python CLI      ──HTTPS + JWT──▶
Tier 2  FastAPI: routes → services → repositories · ai/ (Gemini, server-side key)  ──SQL/TLS──▶
Tier 3  Supabase PostgreSQL (FKs, CHECKs, exclusion constraint against double booking)
```

## Highlights
- **Double booking is impossible**: row lock, overlap check against bookings and maintenance, and a PostgreSQL `EXCLUDE USING gist` constraint. A concurrency test proves exactly 1 of 5 simultaneous bookings wins.
- **Two logins**: staff run everything; customers register, book free vehicles, cancel, view invoices and use three AI tools (assistant, smart search, recommendations), and can only ever see their own data.
- **Accurate billing**: `rate × max(1, days)`, late fees at the booked rate, simulated payments with an overpay guard, printable invoices.
- **5 AI features**: rental assistant (Gemini function calling over 4 whitelisted tools), scored recommendations, natural-language search, dynamic pricing (±20% cap, manager approval), and an AI business report. Each has a rule-based fallback. Details: [docs/ai-features.md](docs/ai-features.md).

## Repository
```
backend/    FastAPI app (app/), tests/, requirements.txt, .env.example
database/   schema.sql, seed.py
frontend/   React + Vite SPA
cli/        rental_cli.py (Typer client for the same API)
docs/       architecture, diagrams, api, ai-features, deployment, presentation, viva, demo-checklist, progress
render.yaml Render blueprint for the API
```

## Quick start (local)
```bash
python -m venv .venv && .venv/Scripts/pip install -r backend/requirements.txt
cp backend/.env.example backend/.env           # set DATABASE_URL, JWT_SECRET, ADMIN_PASSWORD, GEMINI_API_KEY
cd backend
../.venv/Scripts/python ../database/seed.py    # schema + demo data (idempotent)
../.venv/Scripts/python -m uvicorn app.main:app --reload --port 8000   # http://127.0.0.1:8000/docs
../.venv/Scripts/python -m pytest -q
cd ../frontend && npm install && npm run dev    # http://localhost:5173
```
Deployment: [docs/deployment.md](docs/deployment.md). Presentation: [docs/presentation.md](docs/presentation.md). Viva Q&A: [docs/viva.md](docs/viva.md).

> Payments are **simulated** for demonstration. No real money is transferred.
