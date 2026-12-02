# Likely viva questions and answers

## Architecture
**1. Why three tiers instead of two?**
Separation of concerns. The UI can change (we also have a CLI) without touching business rules; business rules are enforced in one place whoever the client is; the database is never exposed to the browser, so credentials and raw SQL cannot leak. Each tier scales and deploys independently (Vercel, Render, Supabase).

**2. What does each tier do here?**
Tier 1: React pages, forms, charts; calls the REST API. Tier 2: FastAPI routes → services (rules, transactions) → repositories (SQL); also the AI services. Tier 3: PostgreSQL tables, constraints, indexes.

**3. Could the frontend query Supabase directly? Why don't you?**
It could with the anon key, but then validation and rules would live in the browser. We don't use the Supabase client at all, and we enabled Row Level Security with no policies, so even the public Supabase REST endpoint returns nothing. All access goes through the backend.

**4. Why repositories (DAO)?** SQL is isolated in one layer, matching the original document's DAO design. Services stay testable and the database can change without touching business logic.

**5. Your document describes a Python CLI. Why a web app?** Section 12 of the document lists a web GUI and dashboards as future enhancements, and Section 10 says the layers can be extended to web without changing the core. We kept the same layering and added React; the CLI (`cli/rental_cli.py`) is still provided and uses the same API.

## Database and concurrency
**6. How do you prevent double booking?** Three layers: (a) transaction with `SELECT … FOR UPDATE` on the vehicle row; (b) service re-checks real overlapping rentals and maintenance inside the lock; (c) PostgreSQL exclusion constraint `EXCLUDE USING gist (vehicle_id WITH =, daterange(rental_date, return_date,'[]') WITH &&) WHERE status IN ('reserved','ongoing')`. We tested two simultaneous requests (exactly one 201, one 409) and a raw SQL insert (rejected by the database).

**7. Why not just use the `availability_status` column?** It can be stale. Availability is computed from actual bookings and maintenance for the requested dates; the column is only kept in sync for display.

**8. What is the transaction boundary?** One transaction per request (`get_db`): commit on success, rollback on any exception. The booking uses a savepoint around the insert so a constraint failure becomes a clean 409.

**9. How is the cost computed?** `days = max(return_date − rental_date, 1)`, `total = rate × days`, calculated on the server and previewed via `/api/rentals/quote`. Late fee = extra days × the daily rate, applied at return.

**10. Date ranges are inclusive?** Yes: the return day is still occupied, so the next rental can start the following day. This is an explicit design choice.

**11. Which constraints exist?** PKs, FKs (RESTRICT on rentals so history is never lost), UNIQUE (email, driver licence, plate), CHECK (rate > 0, amount > 0, dates ordered, enumerated statuses), the exclusion constraint, and indexes on FKs and common filters.

**12. What happens to money data types?** `NUMERIC` in the database (no floating-point errors in storage); the API returns JSON numbers.

## AI
**13. Is this real AI?** There are two kinds of components and we label them honestly. Language understanding and explanations use an LLM (Gemini). The scoring, pricing and outlook are deterministic rule-based/statistical algorithms, which is the right tool for explainable numbers. We do not call the rules "machine learning".

**14. Can the LLM run SQL or change data?** No. The assistant can call only four whitelisted service functions with validated arguments. Booking creates a draft; a person confirms through the normal booking API. Pricing suggestions are never applied automatically.

**15. How do you validate AI output?** Every LLM response is parsed into a Pydantic model (e.g. `SearchFilters`, `BusinessReport`); invalid or out-of-range output is discarded and the deterministic fallback is used. The server also forces dates not to be in the past.

**16. What if Gemini is down or the key is missing?** Each feature falls back to rule-based logic and the UI shows "rule-based mode". We tested this with no key, with an invalid key, and with an injected failing provider.

**17. How does recommendation scoring work?** Budget 30, seats 20, type 20, transmission 10, customer history 10, value for money 10. Seats, budget and vehicle type (when stated) are hard filters, relaxed only if nothing matches, and then the response says so. The breakdown is shown for every result.

**18. How is dynamic pricing computed?** Utilisation of the vehicle over 30 days compared with the average for its category, plus the category's demand trend (last 30 vs previous 30 days) and the rate compared with the category median. Result is capped at ±20%, rounded to ₹10, with a confidence level from the number of bookings and the length of history. Below 2% it says "hold".

**19. Is the demand outlook a forecast model?** No: it is the average of the last three completed months, labelled a statistical estimate. If there are fewer than four completed months it says there is not enough data. We do not report accuracy because we did not back-test.

**20. Is maintenance prediction accurate?** We only call it a risk indicator. Without mileage, sensor data or inspection results we cannot predict failures; the indicator uses days since service, rentals since service and damage reports.

**21. Why is the customer-risk idea not included?** We scoped to five features that can be fully demonstrated; risk scoring on customers is listed as a future enhancement (it would use only late returns, unpaid balances, cancellations and damage, never personal attributes).

**22. How does smart search handle "next weekend"?** The server resolves it relative to today's date to the upcoming Saturday–Sunday and displays the resolved dates, so the user can see the interpretation.

## Security
**23. How is authentication done?** Admin password verified against a bcrypt hash; the API issues a signed JWT (HS256, 8-hour expiry); every data endpoint requires it. Login is rate limited.

**24. Where is the token stored? Is that safe?** In `localStorage`, which is simple but readable by injected scripts. React escapes output by default and we load no third-party scripts, but httpOnly cookies would be the stronger production choice; it is a listed enhancement.

**25. How are secrets handled?** Only in backend environment variables; `.env` files are git-ignored; the built frontend bundle was scanned and contains none of them. In production the app refuses to start with a weak JWT secret or the default admin password. SQLAlchemy is configured not to include bound values in error messages, so personal data does not reach the logs (we tested this).

**26. How do you stop SQL injection?** All SQL uses bound parameters; the LLM never produces SQL; inputs are validated by Pydantic.

**27. How are payments handled?** They are simulated and labelled as such: a reference like `SIM-XXXX` is stored; no real gateway is called. Overpayment and payments on cancelled rentals are rejected.

## Deployment and testing
**28. What is the deployment architecture?** Vercel serves the static React build; Render runs FastAPI; Supabase hosts PostgreSQL. CORS allows only the Vercel origin.

**29. What did you test?** 40 backend tests (cost calculation, overlap rejection including back-to-back edges, concurrency, raw-SQL constraint, return/late fee, payments, auth, AI parsing/scoring/fallbacks) and a 28-step browser test covering login, vehicle and customer creation, search, booking, double-booking rejection, amount, payment, return, availability, maintenance, the AI features, reload persistence, dark mode, mobile layout and sign-out. It ran in development and against a production-style build with a different API origin.

**30. What is not verified?** Live calls to Gemini (no API key during development), and the Supabase/Render/Vercel deployments, which need your accounts. The code handles both situations (fallback mode; deployment guide with a verification checklist).

**31. What are the limitations?** Single admin role; one branch; simulated payments; JWT in localStorage; the free Render tier sleeps; the AI scores are rules, not trained models.

**32. Future work?** Real payment gateway, customer self-service portal, multi-branch, httpOnly cookie auth, customer risk scoring, and genuine ML forecasting once enough history and telematics data exist.
