# Progress checklist

Legend: ✅ implemented and tested · 🟡 implemented, not verifiable here · ⬜ needs your accounts

| Area | Status | Evidence |
|---|---|---|
| 3-tier architecture (React / FastAPI / PostgreSQL) | ✅ | separate tiers; no DB client or secrets in the frontend bundle (scanned) |
| Schema, constraints, indexes, RLS, seed data (31 vehicles, 120 customers, ~880 rentals, ~960 payments, ~135 maintenance) | ✅ | applied to PostgreSQL 16 |
| Admin auth (bcrypt + JWT), protected endpoints, rate limit | ✅ | pytest + e2e |
| Vehicle / customer CRUD, history | ✅ | pytest + e2e |
| Booking with overlap + maintenance checks, concurrency safe | ✅ | pytest (2 simultaneous requests), raw-SQL constraint test, e2e |
| Return, late fee, damage → maintenance record, cancel | ✅ | pytest + e2e |
| Payments (simulated), invoices, CSV export | ✅ | pytest + e2e |
| Maintenance records, service alerts | ✅ | e2e |
| Dashboard and reports | ✅ | e2e, screenshots |
| AI Rental Assistant | ✅ rule-based path · 🟡 Gemini path | tool plumbing tested with an injected provider; tool declarations build for the Gemini SDK |
| AI Recommendations | ✅ | pytest + e2e |
| AI Smart Search | ✅ | pytest + e2e (all four example queries) |
| AI Dynamic Pricing | ✅ | pytest + e2e |
| AI Business Insights (+ maintenance-risk indicator, outlook) | ✅ | pytest + e2e |
| Graceful AI fallback | ✅ | no key, invalid key, failing provider |
| CLI | ✅ | run against the live API |
| Production hardening (CORS, secret checks, log hygiene) | ✅ | verified in a production-style run |
| Production-style run (built frontend, separate API origin) | ✅ | 28/28 e2e steps |
| Data survives backend restart | ✅ | verified |
| Live Gemini responses | 🟡 | needs `GEMINI_API_KEY` (Google's API was reachable and rejected a fake key as expected) |
| Supabase / Render / Vercel deployment | ⬜ | follow `deployment.md` |
