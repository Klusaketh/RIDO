# Viva: Likely Questions and Answers

### Architecture
**1. What is three-tier architecture, and why use it here?**
It splits the system into Presentation (React/CLI), Application (FastAPI business logic) and Data (PostgreSQL), each deployed independently. Each tier can change or scale on its own, the database is never exposed to the browser, and two different front ends (web and CLI) reuse the same business rules.

**2. How is it different from a two-tier app?**
In two-tier, the client talks to the database directly and business logic sits in the UI. Here the browser can only call REST endpoints. It has no DB driver, no DB credentials and no SQL.

**3. Where exactly is the business logic?**
In `backend/app/services/`: rental lifecycle, billing (days, cost, late fee), availability and reports. Routes only validate and delegate. Repositories only run SQL.

**4. What is the DAO / repository layer?**
`backend/app/repositories/` holds the only code that contains SQL. It uses parameterised queries through SQLAlchemy `text()`. Services call repository functions inside a transaction.

**5. Why FastAPI instead of Express?**
Pydantic gives typed request and response validation for free, the docs are generated automatically at `/docs`, and Python has a mature Gemini SDK. The document also proposed a Python service layer.

**6. Why does the frontend never use Supabase directly, even though Supabase has a JS client?**
That would make it two-tier and put business rules (pricing, overlap checks) in the browser, where users can bypass them. We also enabled RLS with no policies, so Supabase's public API returns nothing.

### Booking and data integrity
**7. How do you prevent double booking under concurrency?**
Three layers: (1) `SELECT … FOR UPDATE` locks the vehicle row, so concurrent bookings of that car run one after another; (2) an overlap query against active rentals and open maintenance; (3) a PostgreSQL **exclusion constraint** `EXCLUDE USING gist (vehicle_id WITH =, daterange(rental_date, return_date, '[]') WITH &&) WHERE status IN ('reserved','ongoing')`. A pytest test fires five simultaneous identical bookings: exactly one returns 201 and four return 409.

**8. Why is `btree_gist` needed?**
GiST indexes don't natively support `=` on integers. `btree_gist` adds that operator class, so `vehicle_id WITH =` and the date-range `&&` can live in one exclusion constraint.

**9. Why not just trust `availability_status`?**
A stored flag goes stale: future bookings, maintenance windows, overdue returns. We compute availability from real bookings and maintenance for the requested dates. The stored status is only a cache for "today", recomputed after every change.

**10. How is the rental cost calculated?**
`days = max(1, return_date − rental_date)` and `total = daily_rate × days`. The API returns the formula, for example "₹1,900 × 3 days = ₹5,700".

**11. Late fee?**
`days_late × booked daily rate × multiplier` (default 1.0). The booked rate is `total ÷ days`, so a later price change doesn't affect an existing customer.

**12. What happens on return?**
In one transaction: lock the rental, set `actual_return_date`, compute the late fee, mark it completed, and if damage was reported create a maintenance record. Then the vehicle's status is recomputed.

**13. Why can't a vehicle with rental history be deleted?**
Invoices and payments reference it, and the foreign keys use `ON DELETE RESTRICT`. Deleting it would destroy financial records.

**14. How are transactions handled?**
`transaction()` opens `BEGIN`, commits on success and rolls back if any exception is raised, so a booking never ends up half-written.

### AI
**15. What does "AI" actually mean in this project?**
A large language model (Gemini) does natural-language understanding (chat, search parsing) and writes explanations and summaries. All numbers (scores, prices, availability, metrics) are computed by deterministic code or SQL. We don't claim machine learning.

**16. Why doesn't the LLM run SQL?**
Prompt injection could make it run destructive or data-leaking queries. Instead it can only call four Python tools with fixed parameterised queries, and every tool argument is validated with Pydantic.

**17. Can the assistant book a car by itself?**
No. It can't even draft a car it hasn't just looked up: the server rejects any vehicle ID that didn't come from a search in the same request, so a guessed ID can't produce the wrong booking. It creates a draft. A staff member presses *Confirm*, which goes through the normal booking endpoint with all its checks.

**18. How is the Gemini API key protected?**
It's only in the backend's environment variables (Render), read in `llm_client.py`. It's never sent to the browser or committed. `.env` is gitignored.

**19. What if Gemini is down or the key is missing?**
Each feature has a rule-based fallback and returns `mode: "rule_based"`. The UI shows the mode. There's a 12-second timeout and one quick retry, and after an outage the app goes straight to the rules for 30 seconds.

**20. How do you trust LLM JSON output?**
We send a JSON schema (`response_json_schema`) and validate the reply with Pydantic: enums for vehicle types, ranges for prices and seats. Invalid output is rejected, and the rule parser is used instead.

**21. Explain the recommendation score.**
Out of 100: budget 30 (full marks within budget, then a linear penalty), seats 20 (best when the vehicle fits snugly), type 20 (exact match, or 10 for a related type), transmission 10, customer history 10 (their type preferences), value for money 10 (cheaper within the eligible set). Vehicles that aren't free, or don't have enough seats, are excluded beforehand.

**22. How does dynamic pricing decide?**
Rules on 90-day utilisation (e.g. >75% → +8%, <25% → −8%), comparison with the category average, the category demand trend over 30 days vs the previous 30, price vs the category median, and future bookings. The total is capped at ±20% and rounded. Confidence is high/medium/low based on bookings in the last 90 days. It's never auto-applied.

**23. Is the business report made up by the AI?**
No. The metrics are SQL aggregates over live data. The prompt includes only those numbers and tells the model not to invent any. The output is validated against a schema.

### Security and operations
**24. How is authentication done?**
The admin password is hashed with bcrypt. Login returns an HS256 JWT that expires in 8 hours. A FastAPI dependency checks the bearer token on every protected router. Login is rate limited to 10 per minute, and a dummy hash comparison keeps the response time the same for unknown emails.

**25. How do you prevent SQL injection?**
All values are bound parameters. Dynamic UPDATEs only use whitelisted column names, never user-supplied identifiers.

**26. What about CORS?**
Only the Vercel domain and localhost are allowed, with only the needed methods and headers.

**27. Are payments real?**
No. They're **simulated**: references look like `SIM-UPI-XXXXXXXX`, and the UI and invoice say so. A real gateway is future work.

**28. What does Render's free tier mean for the demo?**
The service sleeps when idle. We warm it up by opening `/api/health` before the demo. The data is safe because it lives in Supabase.

### Limitations
**29. What are the main limitations?**
Customer emails aren't verified and there is one staff role (no manager/clerk split), payments are simulated, pricing and insights are heuristic rather than ML, there's no mileage or sensor data for real predictive maintenance, rates are daily rather than hourly, and the Render free tier has a cold-start delay.

**30. How would you scale it?**
Run stateless API replicas behind a load balancer (JWT means no server sessions), use Supabase connection pooling, add indexes (already on FKs, status and dates), cache dashboard aggregates, and add a background job for reminders.

### Customer portal
**31. What user roles are there?**
Two. **Admin** (rental staff) uses every module. **Customer** can register, see free vehicles, book, cancel an upcoming booking, view their own invoices and use three AI features: the assistant, smart search and recommendations. Pricing and business insights are staff-only because they reveal revenue and other customers. The role is inside the signed JWT and is checked on the server for every request.

**32. How do you stop one customer from seeing another's bookings?**
The customer ID comes only from the signed token. The booking request has no customer field, and one sent anyway is ignored. Opening someone else's invoice returns 404, the same answer as a booking that doesn't exist. Tests cover this with two customers, and another test walks every admin route and confirms that a customer token gets 403.

**33. Can someone edit the browser's storage to become an admin?**
They could make the admin menu appear, but every request would fail with 403. The role is in the signed token, and changing it breaks the signature.

**34. Why are customer passwords in a separate table?**
So a password hash can never slip into a customer list, an invoice or a CSV export. Only `auth_service` reads `customer_accounts`.

**35. What if staff already registered a customer who now wants a login?**
Self-registration refuses an email that already exists, because we don't verify emails and a stranger could otherwise claim that person's history. Staff set the first password from Customers → Login.

**36. Can a customer block the whole fleet with bookings?**
Each account can hold at most 3 upcoming reservations, enforced inside the booking transaction.
