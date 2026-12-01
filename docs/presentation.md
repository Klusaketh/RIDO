# Presentation pack

## Slide outline (12 slides)
1. **Title**: Vehicle Rental Management System · Guide: Mr. Karunakar Eede · team names
2. **Problem**: manual registers and spreadsheets cause double bookings, billing errors, lost maintenance records, no insight (document, Sections 2 and 4)
3. **Existing system limitations**: no real-time availability, fragmented data, no analytics
4. **Proposed solution**: one centralised system for vehicles, customers, rentals, payments, maintenance and reports, with AI on top
5. **3-tier architecture**: diagram from `architecture.md` (React → FastAPI → Supabase PostgreSQL); the browser never reaches the database
6. **Technology stack**: React + Vite + TypeScript + Tailwind; FastAPI + Pydantic + SQLAlchemy; PostgreSQL; Gemini; Vercel / Render / Supabase
7. **Database design**: ER diagram, 5 core tables (+ admins); constraints and the exclusion constraint
8. **Core workflow**: booking sequence diagram; double-booking prevention (row lock + check + DB constraint)
9. **5 AI features**: one line each (see below) and the rule "deterministic logic computes, LLM only understands/explains"
10. **Security**: bcrypt, JWT, validation, rate limiting, CORS allow-list, RLS, secrets only on the server, simulated payments
11. **Deployment**: Vercel + Render + Supabase diagram
12. **Future enhancements**: real payment gateway, customer portal, multi-branch, ML forecasting once mileage/telematics data exists

## 3–5 minute spoken script (~550 words)
"Good morning. Our project is a **Vehicle Rental Management System**.

**The problem.** Small rental businesses still run on registers and spreadsheets. That causes three recurring failures: two customers booked on the same vehicle, billing mistakes, and missed servicing. And the owner has no way to see which vehicles earn money.

**Our solution** is one web application that manages vehicles, customers, rentals, payments and maintenance, and adds five AI features on top of the real data.

**Architecture.** It is a genuine three-tier design. The presentation tier is React. The application tier is a FastAPI service that holds all business rules. The data tier is a PostgreSQL database on Supabase. The browser never connects to the database and never holds a key; every action goes through the API. Our CLI uses the same API, which shows that the business tier is independent of the interface.

**Preventing double bookings.** This was the main problem in the project document, so we enforce it three times: the booking runs in a transaction that locks the vehicle row, the service re-checks real date overlaps and maintenance, and the database itself has an exclusion constraint that makes overlapping bookings impossible. We tested this with two simultaneous requests: exactly one succeeds.

**AI.** We built five features. The **Rental Assistant** understands a request like 'an SUV for five people under three thousand rupees' and calls controlled backend tools; it can only prepare a booking draft, a person confirms. **Recommendations** rank available vehicles with a transparent 100-point score and show the breakdown. **Smart Search** turns a sentence into validated filters and runs a real query. **Dynamic Pricing** suggests rate changes of at most twenty percent from utilisation and demand, with a confidence level, and nothing changes until the admin applies it. **Business Insights** analyses revenue, utilisation, customers and maintenance and writes recommendations.

Importantly, the arithmetic is deterministic and explainable. The language model only understands the sentence or phrases the explanation, and its output is validated. If the model is unavailable the system falls back to rule-based mode and says so. We describe the scoring and forecasts honestly as rules and statistics, not machine learning.

**Security.** Passwords are hashed with bcrypt, endpoints need a JWT, inputs are validated, the API restricts which origins may call it, and payments are clearly simulated.

**Demo.** I'll now sign in, show the dashboard, try to double-book a vehicle, use the assistant to find an SUV, and generate the business report.

Thank you."

## AI features: how each works (for Q&A)
| Feature | Deterministic part | LLM part | Fallback |
|---|---|---|---|
| Rental Assistant | 4 whitelisted tools (search, availability, estimate, draft) over service functions | Understands the request, chooses tools, writes the reply | Rule-based parser + recommendation engine + templated reply |
| Recommendation | 100-point score: budget 30, seats 20, type 20, transmission 10, history 10, value 10; hard filters on seats/budget/type; availability checked in SQL | One-sentence explanation per vehicle | Template sentence from the score reasons |
| Smart Search | Pydantic-validated filters → repository query | Sentence → JSON filters (never data) | Regex/date parser |
| Dynamic Pricing | utilisation vs category, category demand trend, rate vs category median; capped ±20%; confidence from booking count and history length | Rewrites the reasoning | Templated reasoning |
| Business Insights | SQL aggregates, rule-based findings, maintenance-risk indicator, 3-month-average outlook | Writes the narrative from the aggregates; JSON validated | Rule-based report |

**Honest labels:** the maintenance output is a *risk indicator* (service dates, usage, damage reports), not a mechanical prediction. The outlook is a 3-month average, not a trained forecasting model, and no accuracy is claimed.

## Live demo sequence (about 2 minutes)
See `demo-checklist.md`.
