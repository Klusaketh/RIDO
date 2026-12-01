# Deployment guide (Supabase → Render → Vercel)

I could not perform these steps for you: they need your accounts. Everything is prepared (`render.yaml`, `frontend/vercel.json`, `backend/requirements.txt`, `database/schema.sql`, `database/seed.py`). Total time about 30–40 minutes. **Do this the day before the demo, not on the day.**

The same code was verified locally against PostgreSQL 16 in a production-style setup (built frontend on one origin, API on another, `ENVIRONMENT=production`, CORS locked). Supabase, Render and Vercel themselves are **not yet verified**; follow the checks at the end.

## 1. Database: Supabase
1. Create a project at supabase.com (note the database password).
2. **SQL Editor → New query**: paste all of `database/schema.sql` and run. (It drops and recreates the six tables, enables `btree_gist`, and turns on Row Level Security.) Warning: running it again erases data.
3. **Project Settings → Database → Connection string → URI**. Use the **pooled** string (Supavisor, port 6543 in transaction mode, or the session pooler on 5432) and append `?sslmode=require`. Keep it secret.
4. Seed the demo data from your computer (one time):
   ```bash
   cd backend && pip install -r requirements.txt
   DATABASE_URL='<supabase uri>?sslmode=require' ADMIN_EMAIL='you@example.com' ADMIN_PASSWORD='<strong password>' \
     python ../database/seed.py
   ```
   (Use `--reset` only if you want to wipe and reseed.)

## 2. Backend: Render
1. Push this repository to GitHub (the `.gitignore` keeps `.env` files out).
2. Render → **New → Blueprint** → select the repo. It reads `render.yaml` and creates the `fleetpilot-api` web service (root dir `backend`).
3. Fill in the environment variables it asks for:

| Variable | Value |
|---|---|
| `DATABASE_URL` | the Supabase pooled URI with `?sslmode=require` |
| `ADMIN_EMAIL` / `ADMIN_PASSWORD` | the same values you used for seeding (password must not be the demo default) |
| `CORS_ORIGINS` | your Vercel URL, e.g. `https://fleetpilot.vercel.app` (add it after step 3, then redeploy) |
| `GEMINI_API_KEY` | key from aistudio.google.com (optional; without it AI runs in rule-based mode) |
| `GEMINI_MODEL` | a currently available Gemini model name (default `gemini-2.5-flash`; change it if Google has retired it) |
| `JWT_SECRET` | generated automatically |
| `ENVIRONMENT` | `production` (the app refuses to start with a weak secret or the demo password) |

4. After deploy, open `https://<your-service>.onrender.com/api/health`. Expected: `{"status":"ok","database":true,...}`. Open `/docs` for the API explorer.

## 3. Frontend: Vercel
1. Vercel → **Add New Project** → import the repo → **Root Directory: `frontend`** (framework preset: Vite).
2. Environment variable: `VITE_API_URL=https://<your-service>.onrender.com` (no trailing slash, nothing secret).
3. Deploy. Copy the Vercel URL into Render's `CORS_ORIGINS` and redeploy the backend.

## 4. Verify the live system (do not skip)
- [ ] `/api/health` shows `database: true`
- [ ] Sign in with the admin credentials
- [ ] Dashboard shows numbers and charts (data comes from Supabase)
- [ ] Add a vehicle, refresh the page, it is still there
- [ ] Create a rental, then try the same vehicle and dates again: rejected
- [ ] Record a payment, return the vehicle, open the invoice
- [ ] AI Intelligence: Smart Search, Recommendations, Pricing, Business Insights each return results
- [ ] Settings page shows AI provider status (Gemini when a key is set)
- [ ] Browser DevTools → Network: no request goes to supabase.co; the only host called is your API

## Troubleshooting
| Symptom | Cause / fix |
|---|---|
| First request takes 30–60 s | Render free tier sleeps. Open `/api/health` a few minutes before the demo. |
| Browser shows "Cannot reach the server" | Wrong `VITE_API_URL`, or `CORS_ORIGINS` missing the exact Vercel origin (scheme + host, no trailing slash). |
| Backend crashes at start with "JWT_SECRET must be…" | `ENVIRONMENT=production` needs a 32+ character secret and a non-default admin password. |
| `prepared statement … already exists` | You are on the transaction pooler without the setting; the code already passes `prepare_threshold=None`. Confirm you deployed the latest code. |
| `could not connect` / SSL errors | Add `?sslmode=require`; use the pooler host, not the direct host, on networks without IPv6. |
| AI badge says "rule-based mode" | `GEMINI_API_KEY` is missing/invalid, the model name is retired, or the call failed. Features still work; check Render logs for `LLM unavailable`. |
