# REST API Reference

Base URL: `http://127.0.0.1:8000` (local) or `https://<render-service>.onrender.com`. Interactive docs are at **`/docs`** (Swagger).
Every route except `/api/auth/login`, `/api/auth/register` and `/api/health` requires `Authorization: Bearer <JWT>`. `/api/portal/*` needs a **customer** token; everything else needs an **admin** token (otherwise `403 forbidden`).

Errors always look like this: `{"error": {"code": "...", "message": "...", "details": {...}}}`
(`401 unauthorized`, `404 not_found`, `409 booking_conflict | duplicate | conflict`, `422 validation_error | business_rule`, `429 rate_limited`, `503 database_unavailable`).

| Method | Path | Purpose |
|---|---|---|
| POST | `/api/auth/login` | Admin or customer: `{email, password}` → `{access_token, expires_in, role, name}` |
| POST | `/api/auth/register` | Customer self-registration (signs them in) |
| GET | `/api/portal/me` | The signed-in customer's profile |
| GET | `/api/portal/vehicles?from&to&type` | Vehicles free for the period, with the total price |
| GET/POST | `/api/portal/rentals` | Own bookings / book `{vehicle_id, rental_date, return_date}` (always `reserved`, maximum 3 upcoming) |
| POST | `/api/portal/rentals/{id}/cancel` | Cancel own upcoming booking |
| GET | `/api/portal/rentals/{id}/invoice` | Own invoice (someone else's → 404) |
| POST | `/api/portal/search` | Smart search for customers (no plate numbers or service data) |
| POST | `/api/portal/recommendations` | Scored recommendations using the customer's own history |
| POST | `/api/portal/chat` | AI assistant acting only for the signed-in customer |
| GET | `/api/health` | DB + AI status |
| GET | `/api/settings` | System configuration (no secrets) |
| GET/POST | `/api/vehicles` | List (`?type&status&q&from&to`; with dates it returns only genuinely free vehicles) / add |
| GET/PATCH/DELETE | `/api/vehicles/{id}` | Read / update (price excluded) / delete (blocked if it has rental history) |
| GET | `/api/vehicles/{id}/availability?from&to` | `{available, conflicts[]}` |
| POST | `/api/vehicles/{id}/rate` | Apply a new price: `{rental_rate, confirm: true}` |
| GET/POST | `/api/customers` | List (`?q`) / register |
| GET/PATCH/DELETE | `/api/customers/{id}` | Read / update / delete (blocked if it has history) |
| GET | `/api/customers/{id}/rentals` | Rental history |
| POST | `/api/customers/{id}/portal-access` | Staff set or reset a customer's password |
| GET | `/api/rentals` | `?status&customer_id&vehicle_id&limit` |
| POST | `/api/rentals/quote` | Price + availability preview |
| POST | `/api/rentals` | **Book**: 201 `{rental, calculation}` or 409 `booking_conflict` |
| POST | `/api/rentals/{id}/start` | Pick-up (reserved → ongoing) |
| POST | `/api/rentals/{id}/return` | `{actual_return_date?, damage_reported, damage_notes}` → late fee, status |
| POST | `/api/rentals/{id}/cancel` | Reserved → cancelled (simulated payments refunded) |
| GET | `/api/rentals/{id}/invoice` | Invoice JSON |
| GET/POST | `/api/payments` | List / record a **simulated** payment (Cash, Card, UPI) |
| GET/POST | `/api/maintenance` | List / log (409 if the vehicle is booked then) |
| PATCH/DELETE | `/api/maintenance/{id}` | Update (completing a service moves the service dates) / delete |
| GET | `/api/reports/dashboard` | All dashboard data in one call |
| GET | `/api/reports/summary`, `/revenue-trend`, `/most-rented`, `/top-customers`, `/maintenance-costs` | Reports |
| GET | `/api/reports/export.csv?kind=rentals\|payments\|vehicles\|customers\|most-rented\|top-customers\|revenue-trend` | CSV export |
| POST | `/api/ai/chat` | Rental assistant (function calling) |
| POST | `/api/ai/recommendations` | Scored recommendations |
| POST | `/api/ai/search` | Natural-language search |
| POST | `/api/ai/pricing` | Pricing suggestions |
| GET | `/api/ai/business-insights` | AI business report |
| GET | `/api/ai/status` | LLM provider status |

### Example: booking
```http
POST /api/rentals
{"customer_id": 46, "vehicle_id": 31, "rental_date": "2026-12-01", "return_date": "2026-12-04"}

201 {"rental": {"rental_id": 583, "status": "ongoing", "total_amount": 5700, ...},
     "calculation": {"daily_rate": 1900, "days": 3, "total_amount": 5700, "formula": "₹1,900.00 × 3 days = ₹5,700.00"}}

# same vehicle, overlapping dates
409 {"error": {"code": "booking_conflict", "message": "Vehicle already booked for these dates",
     "details": {"conflicts": [{"kind": "rental", "id": 583, "from": "2026-12-01", "to": "2026-12-04", "status": "ongoing"}]}}}
```
