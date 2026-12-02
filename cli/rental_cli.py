"""RIDO command-line client — a second presentation tier over the SAME REST API.

The project document specified a CLI front end; the web app and this CLI share one
business layer (FastAPI) and one database. The CLI never touches the database.

    pip install typer httpx
    set RIDO_API=http://127.0.0.1:8000        (or the Render URL)
    python cli/rental_cli.py login admin@rido.in
    python cli/rental_cli.py vehicles list --type SUV
    python cli/rental_cli.py vehicles add TS09AB1234 Tata Punch SUV 1900 --seats 5
    python cli/rental_cli.py rentals create 1 10 2026-12-05 2026-12-08
    python cli/rental_cli.py rentals return 42
    python cli/rental_cli.py ai search "automatic SUV under 3000 for 5 people tomorrow"
"""
import json
import os
import sys
from pathlib import Path

for _s in (sys.stdout, sys.stderr):           # Windows consoles default to cp1252 (no ₹ / ✓)
    try:
        _s.reconfigure(encoding="utf-8")
    except AttributeError:
        pass
from typing import Optional

import httpx
import typer

API = os.environ.get("RIDO_API", "http://127.0.0.1:8000").rstrip("/")
TOKEN_FILE = Path.home() / ".rido_token"

app = typer.Typer(help="RIDO Vehicle Rental CLI (talks to the REST API only)")
vehicles_app = typer.Typer(help="Vehicle commands")
rentals_app = typer.Typer(help="Rental commands")
ai_app = typer.Typer(help="AI commands")
app.add_typer(vehicles_app, name="vehicles")
app.add_typer(rentals_app, name="rentals")
app.add_typer(ai_app, name="ai")


def _call(method: str, path: str, body: dict | None = None, params: dict | None = None):
    headers = {}
    if TOKEN_FILE.exists():
        headers["Authorization"] = f"Bearer {TOKEN_FILE.read_text().strip()}"
    try:
        r = httpx.request(method, f"{API}/api{path}", json=body, params=params, headers=headers, timeout=60)
    except httpx.HTTPError as e:
        typer.secho(f"Cannot reach API at {API}: {type(e).__name__}", fg="red")
        raise typer.Exit(2)
    if r.status_code >= 400:
        err = r.json().get("error", {}) if r.headers.get("content-type", "").startswith("application/json") else {}
        typer.secho(f"✗ {r.status_code} {err.get('message', r.text)}", fg="red")
        if err.get("details", {}).get("conflicts"):
            for c in err["details"]["conflicts"]:
                typer.echo(f"    conflict: {c['kind']} #{c['id']} {c['from']} → {c['to']} ({c['status']})")
        raise typer.Exit(1)
    return r.json() if r.content else None


def _table(rows: list[dict], cols: list[str]):
    if not rows:
        typer.echo("(no rows)")
        return
    widths = {c: max(len(c), *(len(str(r.get(c, ""))) for r in rows)) for c in cols}
    typer.secho("  ".join(c.ljust(widths[c]) for c in cols), bold=True)
    for r in rows:
        typer.echo("  ".join(str(r.get(c, "")).ljust(widths[c]) for c in cols))


@app.command()
def login(email: str, password: str = typer.Option(..., prompt=True, hide_input=True)):
    """Log in as admin and store the JWT in ~/.rido_token."""
    tok = _call("POST", "/auth/login", {"email": email, "password": password})
    TOKEN_FILE.write_text(tok["access_token"])
    typer.secho(f"✓ Logged in as {tok['email']} (token valid {tok['expires_in'] // 3600}h)", fg="green")


@app.command()
def health():
    typer.echo(json.dumps(_call("GET", "/health"), indent=2))


@vehicles_app.command("list")
def vehicles_list(type: Optional[str] = None, status: Optional[str] = None,
                  start: Optional[str] = typer.Option(None, "--from"), end: Optional[str] = typer.Option(None, "--to")):
    params = {k: v for k, v in {"type": type, "status": status, "from": start, "to": end}.items() if v}
    _table(_call("GET", "/vehicles", params=params),
           ["vehicle_id", "plate_number", "brand", "model", "type", "rental_rate", "seating_capacity",
            "transmission", "availability_status"])


@vehicles_app.command("add")
def vehicles_add(plate: str, brand: str, model: str, type: str, rate: float, seats: int = 5,
                 transmission: str = "Manual", fuel: str = "Petrol"):
    v = _call("POST", "/vehicles", {"plate_number": plate, "brand": brand, "model": model, "type": type,
                                     "rental_rate": rate, "seating_capacity": seats, "transmission": transmission,
                                     "fuel_type": fuel})
    typer.secho(f"✓ Vehicle #{v['vehicle_id']} {v['brand']} {v['model']} added", fg="green")


@rentals_app.command("list")
def rentals_list(status: Optional[str] = None, limit: int = 20):
    params = {"limit": limit, **({"status": status} if status else {})}
    _table(_call("GET", "/rentals", params=params),
           ["rental_id", "customer_name", "vehicle_model", "rental_date", "return_date", "status", "total_amount",
            "balance_due"])


@rentals_app.command("create")
def rentals_create(customer_id: int, vehicle_id: int, rental_date: str, return_date: str):
    out = _call("POST", "/rentals", {"customer_id": customer_id, "vehicle_id": vehicle_id,
                                     "rental_date": rental_date, "return_date": return_date})
    r, c = out["rental"], out["calculation"]
    typer.secho(f"✓ Rental #{r['rental_id']} {r['status']}: {r['vehicle_brand']} {r['vehicle_model']} "
                f"for {r['customer_name']}", fg="green")
    typer.echo(f"  {c['formula']}")


@rentals_app.command("return")
def rentals_return(rental_id: int, damage: bool = False, notes: Optional[str] = None):
    out = _call("POST", f"/rentals/{rental_id}/return", {"damage_reported": damage, "damage_notes": notes})
    typer.secho(f"✓ Rental #{rental_id} completed. Days late: {out['days_late']}, late fee ₹{out['late_fee']:,.2f}. "
                f"Vehicle is now {out['vehicle_status']}.", fg="green")


@rentals_app.command("cancel")
def rentals_cancel(rental_id: int):
    out = _call("POST", f"/rentals/{rental_id}/cancel")
    typer.secho(f"✓ Rental #{rental_id} cancelled ({out['payments_refunded']} simulated payment(s) refunded)", fg="green")


@ai_app.command("search")
def ai_search(query: str):
    out = _call("POST", "/ai/search", {"query": query})
    typer.secho(f"[{out['mode']}] {out['interpretation']} — {out['count']} result(s)", fg="cyan")
    rows = [{**v, "estimate": f"₹{v['estimate']['total_amount']:,.0f}"} for v in out["results"]]
    _table(rows, ["vehicle_id", "brand", "model", "type", "seating_capacity", "transmission", "rental_rate", "estimate"])


@ai_app.command("recommend")
def ai_recommend(budget: float, passengers: int, days: int = 1, type: Optional[str] = None):
    body = {"budget_per_day": budget, "passengers": passengers, "duration_days": days,
            **({"vehicle_type": type} if type else {})}
    out = _call("POST", "/ai/recommendations", body)
    typer.secho(f"[{out['mode']}] {out['summary']}", fg="cyan")
    for r in out["recommendations"]:
        v = r["vehicle"]
        typer.echo(f"  {r['match_score']:>3}/100  {v['brand']} {v['model']} — ₹{r['estimate']['total_amount']:,.0f}  {r['explanation']}")


if __name__ == "__main__":
    app()
