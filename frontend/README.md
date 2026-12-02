# RIDO frontend (Tier 1)

React 18 + Vite + TypeScript admin console for the RIDO vehicle rental API.
Runtime dependencies: react, react-dom, react-router-dom, framer-motion (animation), lucide-react (icons) and two self-hosted fonts (Sora, Inter).
Charts are our own SVG. Vehicle photos come from Wikimedia Commons; credits are in `src/vehiclePhotos.json` and on the Photo credits page.

## Run locally

```bash
cd frontend
npm install
npm run dev        # http://localhost:5173
```

The dev server proxies `/api` to the FastAPI backend at `http://127.0.0.1:8000`, so start the backend first.
Sign in with `ADMIN_EMAIL` / `ADMIN_PASSWORD` from `backend/.env`.

## Build and deploy (Vercel)

```bash
npm run build      # type-checks, then outputs dist/
```

On Vercel: framework **Vite**, root directory `frontend`, and set the environment variable
`VITE_API_URL` to the backend's public URL (no trailing slash), e.g. `https://rido-api.onrender.com`.
Add the Vercel URL to the backend's `CORS_ORIGINS`. `vercel.json` rewrites all paths to `index.html` for client-side routing.

## Pages

| Area | What it does |
|---|---|
| Dashboard | KPIs, 12-month revenue, payment-method split, rentals by type, recent bookings, service due |
| Rentals | Filter by status/overdue; new booking with live quote and only-free vehicles; pickup, return (late fee, damage), cancel, record payment, printable invoice |
| Vehicles | CRUD, "free between dates" filter, availability check. Rate changes go through the confirmed `/rate` endpoint |
| Customers | CRUD, search, rental history |
| Payments | Simulated payments list with totals |
| Maintenance | CRUD, quick complete; booking conflicts are shown inline |
| Reports | Revenue and rental trends, most-rented vehicles, top customers, maintenance costs, CSV exports |
| AI tools | Rental assistant chat (drafts open the real booking form), smart search, recommendations, pricing suggestions (apply needs confirmation), business insights. Every AI result shows whether it came from Gemini or the rule-based fallback |

## Notes

- `package.json` overrides `rollup` with `@rollup/wasm-node`. Windows Application Control on this machine
  blocks Rollup's native `.node` binary. The WASM build behaves the same and is slightly slower. Remove the override if your machine allows native modules.
- The session token is kept in `localStorage` and cleared when it expires or the API returns 401.
