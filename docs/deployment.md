# Deployment Guide

| Tier | Host | Status |
|---|---|---|
| 3 · Database | Supabase PostgreSQL (project `ksnfagnlslkxyigtsftb`, region ap-northeast-1) | **Done**: schema applied and demo data seeded |
| 2 · API | Render web service (Python, Singapore region) | Needs a GitHub repo and a Render account |
| 1 · Web | Vercel (Vite static build) | Needs a GitHub repo and a Vercel account |

## 1. Database (Supabase)

1. Supabase → **Connect** → **Session pooler** gives the IPv4 connection string. Don't use the direct `db.<ref>.supabase.co` host: it's IPv6-only and Render can't reach it.
   ```
   postgresql://postgres.<project-ref>:<url-encoded-password>@aws-1-ap-northeast-1.pooler.supabase.com:5432/postgres?sslmode=require
   ```
   URL-encode special characters in the password (`@` → `%40`).
2. Apply the schema and seed. Both are idempotent, so they're safe to re-run:
   ```bash
   cd backend
   DATABASE_URL="<pooler url>" ADMIN_EMAIL=admin@rido.in ADMIN_PASSWORD="<strong password>" \
     python ../database/seed.py          # add --reset to wipe and reseed
   ```
   You can also paste `database/schema.sql` into Supabase → SQL Editor and run only the seed script.
3. RLS is enabled on every table with no policies. That means Supabase's auto-generated public REST API returns nothing. Only our backend, which connects as `postgres`, can read or write.

## 2. Backend (Render)

1. Push the repo to GitHub (the `.env` files are gitignored).
2. Render → **New → Blueprint** → select the repo. It reads `render.yaml`. Or create a **Web Service** by hand:
   - Root directory: `backend`
   - Build: `pip install -r requirements.txt`
   - Start: `uvicorn app.main:app --host 0.0.0.0 --port $PORT --proxy-headers --forwarded-allow-ips='*'`
   - Health check path: `/api/health`
3. Environment variables:

| Key | Value |
|---|---|
| `PYTHON_VERSION` | `3.11.9` |
| `DATABASE_URL` | Supabase **session pooler** URL (above) |
| `JWT_SECRET` | 48+ random chars (`python -c "import secrets;print(secrets.token_urlsafe(48))"`) |
| `GEMINI_API_KEY` | Google AI Studio key (if empty, every AI feature runs in rule-based mode) |
| `GEMINI_MODEL` | `gemini-3.5-flash-lite` |
| `CORS_ORIGINS` | `https://<your-app>.vercel.app,http://localhost:5173` |
| `ADMIN_EMAIL` / `ADMIN_PASSWORD` | Must match what the seed used |
| `TIMEZONE` | `Asia/Kolkata` |

4. Verify: `curl https://<service>.onrender.com/api/health` should return `"database":"up"`.

## 3. Frontend (Vercel)

1. Vercel → **Add New Project** → import the repo → **Root Directory: `frontend`** → framework preset **Vite**.
2. Environment variable: `VITE_API_URL=https://<service>.onrender.com`. Use no trailing slash and no `/api`.
3. Deploy. `frontend/vercel.json` rewrites all routes to `index.html`, so deep links work.
4. Copy the Vercel URL into Render's `CORS_ORIGINS` and redeploy the backend.

## 4. Post-deploy checks
- Log in on the Vercel URL. Then: Dashboard loads → create a booking → try the same dates again (expect 409) → record a payment → return the vehicle.
- `GET /api/health` reports `ai.mode: "ai"` once `GEMINI_API_KEY` is set.
- Restart the Render service (Manual Deploy → Restart), refresh the site, and confirm the data is still there. It lives in Supabase, not on Render.

## 5. Local development
```bash
# backend
python -m venv .venv && .venv/Scripts/pip install -r backend/requirements.txt
cp backend/.env.example backend/.env      # fill in values
cd backend && ../.venv/Scripts/python -m uvicorn app.main:app --reload --port 8000
# tests (disposable TEST_DATABASE_URL)
../.venv/Scripts/python -m pytest -q
# frontend
cd frontend && npm install && npm run dev  # http://localhost:5173 (proxies /api to :8000)
```
Windows note: if Windows Application Control blocks psycopg's bundled DLL ("no pq wrapper available"), add a PostgreSQL `bin` folder containing `libpq.dll` to `PATH` and set `PSYCOPG_IMPL=python`. Render (Linux) isn't affected.

## Free-tier caveat
Render free services sleep after about 15 minutes idle and take 30–60 seconds to wake. Open `/api/health` a few minutes before the presentation (see `demo-checklist.md`).
