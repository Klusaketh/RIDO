# REST API

Interactive docs (Swagger UI): `GET /docs` on the backend. All endpoints except `/api/health` and `/api/auth/login` need `Authorization: Bearer <token>`.
Errors are JSON: `{"error": "<code>", "message": "<human text>"}` (400/401/404/409/422/429/500).

| Method | Path | Purpose |
|---|---|---|
| GET | `/api/health` | DB and AI provider status (public) |
| POST | `/api/auth/login` | `{email,password}` → JWT (rate limited) |
| GET | `/api/auth/me` | current admin |
| GET/POST | `/api/vehicles` | list (filters `q,type,transmission,status,min_seats,max_price,from,to`) / add |
| GET/PUT/DELETE | `/api/vehicles/{id}` | details with maintenance history / update / delete (409 if it has rentals) |
| GET | `/api/vehicles/{id}/availability?from&to` | availability with reason |
| POST | `/api/vehicles/{id}/rate` | apply a new daily rate (used to accept an AI suggestion) |
| GET/POST | `/api/customers` | list/search / register |
| GET/PUT/DELETE | `/api/customers/{id}` | details with history / update / delete |
| GET | `/api/customers/{id}/rentals` | rental history |
| GET | `/api/rentals?status=` | list |
| GET | `/api/rentals/quote?vehicle_id&from&to` | server-side price preview + availability |
| POST | `/api/rentals` | book (409 on overlap) |
| POST | `/api/rentals/{id}/return` | return vehicle; late fee; optional damage report |
| POST | `/api/rentals/{id}/cancel` | cancel and release dates |
| GET | `/api/rentals/{id}/invoice` | invoice data |
| GET/POST | `/api/payments` | list / record (simulated, Cash/Card/UPI, cannot exceed balance) |
| GET/POST/PUT/DELETE | `/api/maintenance` | maintenance records |
| GET | `/api/reports/dashboard` `/summary` `/revenue-trend` `/most-rented` `/top-customers` `/maintenance-costs` | reporting |
| GET | `/api/reports/export.csv` | rentals export |
| GET | `/api/ai/status` | LLM configured? |
| POST | `/api/ai/chat` | AI Rental Assistant |
| POST | `/api/ai/recommendations` | ranked recommendations |
| POST | `/api/ai/search` | natural-language search |
| POST | `/api/ai/pricing` | pricing suggestions (advisory) |
| GET | `/api/ai/business-insights` | business report (also contains maintenance-risk indicators and a demand outlook) |

## Example: smart search
```http
POST /api/ai/search
{"query": "Show available automatic cars under ₹2,000"}

200 {"mode":"rule_based","filters":{"vehicle_class":"car","transmission":"Automatic","max_price":2000.0,...},
     "resolved_dates":{"from":"2026-12-01","to":"2026-12-01","days":1},"count":1,"results":[{...}],"notes":[]}
```
`mode` is `llm` when Gemini produced the filters, `rule_based` otherwise. The filters are always validated by the server before the database is queried.

## Example: booking conflict
```http
POST /api/rentals  {"customer_id":3,"vehicle_id":8,"rental_date":"2026-12-21","return_date":"2026-12-23"}
409 {"error":"conflict","message":"Vehicle already booked from 2026-12-20 to 2026-12-22"}
```
