# Progress Checklist
*Last updated: 2026-12-02*

Legend: ✅ implemented & verified · 🔒 blocked on a credential or account · ⏳ pending

## Tier 3: Database
| Item | Status |
|---|---|
| schema.sql: 5 document entities + admins, FKs, CHECKs, UNIQUEs, indexes, RLS on | ✅ |
| Exclusion constraint (btree_gist) against overlapping bookings | ✅ pytest: the DB itself rejects an overlap with SQLSTATE 23P01 |
| Idempotent seed: 45 customers, 30 vehicles, 1,045 rentals, 977 payments, 172 maintenance | ✅ |
| **Supabase** (project `ksnfagnlslkxyigtsftb`, session pooler `aws-1-ap-northeast-1`) | ✅ schema applied + seeded, verified by row counts |

## Tier 2: Backend (FastAPI)
| Item | Status |
|---|---|
| JWT login, bcrypt, all routers protected, rate limiting (login 10/min, AI 30/min) | ✅ |
| Vehicles / Customers / Maintenance CRUD with business rules | ✅ |
| Booking: row lock + overlap check (rentals + maintenance) + constraint → 409 | ✅ 5 concurrent requests → exactly 1 wins |
| Pickup, return (late fee at booked rate, damage → maintenance job), cancel (refund) | ✅ |
| Simulated payments with overpay guard, invoice | ✅ |
| Reports, dashboard, CSV export | ✅ |
| Consistent JSON errors, no stack traces | ✅ |
| **Customer portal**: registration, role separation, own bookings/invoices only, 3-reservation limit, staff password reset | ✅ |
| pytest | ✅ **35/35 passing** (run before the final timeout settings were changed; see the Windows note below) |

## AI features (all have a rule-based fallback)
| Feature | Rule-based mode | Gemini mode |
|---|---|---|
| Rental Assistant (function calling over 4 tools, draft → confirm) | ✅ API + UI | ✅ verified live |
| Recommendations (score /100 + breakdown) | ✅ API + UI | ✅ verified live |
| Smart Search (sentence → validated filters) | ✅ API + UI | ✅ verified live |
| Dynamic Pricing (±20% cap, apply needs confirmation) | ✅ API + UI | ✅ verified live |
| Business Insights report | ✅ API + UI | ✅ verified live |
| Fix: an exact requested type now always ranks above related types | ✅ |

Model: `gemini-3.5-flash-lite` (Google no longer offers `gemini-2.5-flash` to new accounts). `e2e/gemini_check.py` runs all five features against the live API and reports any that fell back to rules; last run on 2026-12-02: all used Gemini, 1–4 s each.

## Tier 1: Frontend (React 18 + Vite 5 + TypeScript, built in a parallel session)
| Item | Status |
|---|---|
| Pages: Login, Dashboard, Rentals, Vehicles, Customers, Payments, Maintenance, Reports, Settings, 5 AI pages | ✅ |
| Production build (`npm run build`) | ✅ 259 kB JS / 22 kB CSS, no type errors |
| No secrets or DB access in the bundle (only `VITE_API_URL`) | ✅ checked |
| Windows App Control workaround: rollup → `@rollup/wasm-node` override | ✅ (Vercel unaffected) |

## End-to-end (Playwright + Edge, `e2e/smoke_test.py`, against the local stack)
**16/16 steps passing**: login · add vehicle · register customer · search free vehicles · create rental (₹1,900 × 3 = ₹5,700 verified) · overlapping booking blocked (UI hides the vehicle, API returns 409) · record payment · return vehicle · availability back to Available · maintenance record · AI smart search · AI recommendations · AI pricing · AI business insights · AI assistant draft · persistence after reload on every page. Screenshots are in `e2e/screens/`.

**Customer portal (`e2e/portal_test.py`): 11/11 steps passing** on the local database; the first 9 (before customer smart search and recommendations were added) also **on Supabase** (production build, API on a separate origin, so CORS is exercised too): register · no access to admin pages · book · own invoice · book through the assistant, smart search and recommendations · cancel · admin hands over the vehicle · admin resets the password · phone layout. `e2e/cleanup.py` removes the test records.

## Design (December 2026)
Dark-first "night highway" design system with a light switch · 29 of 30 vehicles with a real photo of the exact model (Ather 450X uses a drawing) · filters, sorting and match scores · animated booking drawer whose success screen appears only after the server saved the booking · animated dashboard with a real activity feed · own screens for all five AI features, each labelled **Gemini AI** or **Rule-based**.

Tested on **Supabase** in Edge: admin 16/16, customer 11/11, `e2e/ux_test.py` (filters, sorting, live prices, keyboard focus, refused booking, themes, photo fallback, reduced motion) 9/9. `e2e/visual_tour.py` opens pages on desktop, tablet and phone: no console errors, broken images or sideways scrolling.

**Windows note:** Windows App Control sometimes blocks `btree_gist.dll` of the local test database, which makes local pytest runs fail. Supabase and Render are not affected.

## Other deliverables
| Item | Status |
|---|---|
| CLI (Typer) over the REST API | ✅ |
| Docs: diagrams (doc §8.1–8.4, §10), architecture, API, AI features, deployment, presentation script, viva (30 Q&A), demo checklist | ✅ |
| `render.yaml` blueprint, `vercel.json`, `.env.example` files | ✅ |

## Remaining
| Item | Status | Needs |
|---|---|---|
| Git repo + push | 🔒 | your OK + a GitHub repo |
| Backend on Render | 🔒 | Render account (steps in `deployment.md`) |
| Frontend on Vercel | 🔒 | Vercel account, `VITE_API_URL` = Render URL |
| Re-run `e2e/smoke_test.py --url <vercel-url>` | ⏳ | after deployment |
| Rotate the Supabase DB password (it was shared in chat) | ⏳ | after the event |
