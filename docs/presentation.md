# Stage Presentation: RIDO Vehicle Rental Management System
*Guide / Mentor: Mr. Karunakar Eede* · Target length: about 4 minutes of talk plus about 3 minutes of live demo

---

### 1. Problem (20 s)
"Small and mid-sized rental businesses still run on registers, phone calls and Excel. Our project document lists what goes wrong: **double bookings**, **billing errors**, **missed servicing**, **scattered customer records**, and **no insight** into what's actually earning money."

### 2. Limitations of the existing system (15 s)
"Availability isn't real-time, so two staff can promise the same car. Costs and late fees are calculated by hand. Service dates live in someone's memory. And the owner can't see trends like the most-rented vehicles or seasonal demand."

### 3. Our solution (20 s)
"RIDO is a centralised web system covering the document's five modules: **Vehicles, Customers, Rentals, Payments, Maintenance**, plus reports. On top of that we added **five AI features** that work on the live business data. The document proposed a CLI. We kept its layered DAO → Service design and built the web GUI and dashboards from its *Future Enhancements* section. We also kept a CLI that calls the same API."

### 3b. Two kinds of users (20 s)
"There are two logins. **Staff (admin)** run the whole business. **Customers** register themselves, see only the vehicles that are free for their dates, book, cancel and view their invoices. They also get three of the AI features: the assistant, smart search and recommendations. Pricing and business insights stay with staff. A customer's booking stays *Reserved* until staff hand over the keys. Customers can never see each other's data, because the server takes their identity from the signed login token and not from anything the browser sends."

### 4. Three-tier architecture (40 s), show the architecture diagram
- "**Tier 1, Presentation**: a React app on Vercel, plus a command-line client. It holds no database credentials and no AI keys. It only calls our REST API."
- "**Tier 2, Application**: FastAPI on Render. It has routes, middleware for JWT auth, rate limiting and validation, then **services** for the business rules, then **repositories**, the only place SQL exists. The AI module sits inside this tier."
- "**Tier 3, Data**: PostgreSQL on Supabase, with foreign keys, CHECK constraints and an exclusion constraint."
- "Because the tiers are separate, the web app and the CLI share exactly the same business logic."

### 5. Technology stack (15 s)
React 18 + Vite + TypeScript, Framer Motion, our own CSS design system and SVG charts · FastAPI, Pydantic v2, SQLAlchemy 2, psycopg 3, PyJWT, bcrypt · Supabase PostgreSQL · Google Gemini · Vercel + Render.

### 6. Database design (20 s), show the ER diagram
"Five entities exactly as in the document. A customer has many rentals, a vehicle has many rentals and many maintenance records, and a rental has many payments. Emails, licence numbers and plate numbers are unique. Money values are NUMERIC with CHECKs."

### 7. Double-booking prevention (40 s), the key technical point
"This was the document's number-one problem, so we defend in **three layers**:
1. When a booking starts we **lock the vehicle row** (`SELECT … FOR UPDATE`), so two simultaneous requests for the same car queue up.
2. We check **real overlaps**: existing bookings *and* scheduled maintenance. We don't trust a status flag.
3. The database has an **exclusion constraint** on `(vehicle_id, date range)`. Even if code had a bug, PostgreSQL itself refuses an overlapping booking.

Our automated test fires five identical bookings at the same instant. Exactly one succeeds and four get HTTP 409."

### 8. AI features (50 s)
"We use AI for **language** and deterministic code for **numbers**:
1. **Rental Assistant**: chat like *'SUV for 5 people, 3 days, under ₹3,500'*. Gemini can only call four whitelisted tools and **never writes SQL**. It prepares a booking *draft* that staff confirm.
2. **Recommendations**: a transparent score out of 100 (budget, seats, type, transmission, history, value), with an AI explanation.
3. **Smart Search**: a sentence becomes validated JSON filters, and then a normal database query runs.
4. **Dynamic Pricing**: utilisation and demand-trend rules, capped at ±20%, with a confidence level. It's **never auto-applied**; a manager approves it.
5. **Business Report**: real SQL metrics turned into an executive summary and recommendations.

If Gemini is unavailable, every feature falls back to rules, and the screen tells you which mode you're seeing."

### 9. Security (15 s)
"bcrypt password hashing and JWT with expiry. Every API route except login, registration and the health check is protected, with separate admin and customer roles. Pydantic validates every input, login and AI calls are rate limited, and secrets live only in environment variables. Row-Level Security blocks Supabase's public API. Payments are clearly **simulated**."

### 10. Deployment (10 s)
"Vercel serves the frontend, Render runs the API, and Supabase holds the data, so a server restart loses nothing."

### 11. Live demo (about 3 min), follow `demo-checklist.md`

### 12. Future enhancements (15 s)
"A real payment gateway (Razorpay/UPI intent), a mobile app, email verification for customer accounts, multi-branch support, GPS/IoT mileage for true predictive maintenance, and an ML demand-forecasting model once enough history exists."

**Closing line:** "RIDO turns the document's manual, error-prone process into a real-time system where double bookings are impossible by design, and AI helps the owner decide, without ever taking control away from them."
