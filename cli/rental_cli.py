"""Command-line client for the Vehicle Rental Management System.

A second presentation-tier client: it talks only to the REST API (never to the database),
which shows that the business tier is independent of the web UI. The original project
document specified a CLI; this keeps that requirement.

  python cli/rental_cli.py login
  python cli/rental_cli.py vehicles list --type SUV
  python cli/rental_cli.py rentals create --customer 5 --vehicle 12 --from 2026-12-10 --to 2026-12-13
  python cli/rental_cli.py ai search "automatic SUV under 3000 tomorrow"
"""
import json
import os
from pathlib import Path

import requests
import typer

app = typer.Typer(help="Vehicle Rental Management CLI (talks to the REST API)", no_args_is_help=True)
vehicles = typer.Typer(help="Vehicle commands", no_args_is_help=True)
customers = typer.Typer(help="Customer commands", no_args_is_help=True)
rentals = typer.Typer(help="Rental commands", no_args_is_help=True)
payments = typer.Typer(help="Payment commands", no_args_is_help=True)
ai = typer.Typer(help="AI commands", no_args_is_help=True)
for name, sub in (("vehicles", vehicles), ("customers", customers), ("rentals", rentals), ("payments", payments), ("ai", ai)):
    app.add_typer(sub, name=name)

API = os.environ.get("RENTAL_API_URL", "http://localhost:8000").rstrip("/")
TOKEN_FILE = Path.home() / ".fleetpilot_token"


def _headers() -> dict:
    if not TOKEN_FILE.exists():
        typer.secho("Not logged in. Run: rental_cli.py login", fg="red", err=True)
        raise typer.Exit(1)
    return {"Authorization": f"Bearer {TOKEN_FILE.read_text().strip()}"}


def _call(method: str, path: str, **kw):
    try:
        r = requests.request(method, API + path, headers=_headers(), timeout=45, **kw)
    except requests.RequestException:
        typer.secho(f"Cannot reach the API at {API}", fg="red", err=True)
        raise typer.Exit(2)
    if r.status_code >= 400:
        try:
            msg = r.json().get("message", r.text)
        except ValueError:
            msg = r.text
        typer.secho(f"Error {r.status_code}: {msg}", fg="red", err=True)
        raise typer.Exit(1)
    return r.json() if r.content else None


def _table(rows: list[dict], cols: list[str]) -> None:
    if not rows:
        typer.echo("(no results)")
        return
    widths = {c: max(len(c), *(len(str(r.get(c, ""))) for r in rows)) for c in cols}
    typer.secho("  ".join(c.upper().ljust(widths[c]) for c in cols), bold=True)
    for r in rows:
        typer.echo("  ".join(str(r.get(c, "")).ljust(widths[c]) for c in cols))


@app.command()
def login(email: str = typer.Option(..., prompt=True), password: str = typer.Option(..., prompt=True, hide_input=True)):
    """Sign in as an administrator and store the token locally."""
    r = requests.post(API + "/api/auth/login", json={"email": email, "password": password}, timeout=30)
    if r.status_code != 200:
        typer.secho("Login failed: " + r.json().get("message", "unknown error"), fg="red", err=True)
        raise typer.Exit(1)
    TOKEN_FILE.write_text(r.json()["access_token"])
    TOKEN_FILE.chmod(0o600)
    typer.secho(f"Logged in as {email}", fg="green")


@app.command()
def summary():
    """Show headline business figures."""
    s = _call("GET", "/api/reports/summary")
    for k, v in s.items():
        typer.echo(f"{k.replace('_', ' '):24s} {v}")


@vehicles.command("list")
def vehicles_list(type: str = None, status: str = None, q: str = None,
                  date_from: str = typer.Option(None, "--from", help="YYYY-MM-DD"), date_to: str = typer.Option(None, "--to", help="YYYY-MM-DD")):
    """List vehicles; with --from/--to only vehicles free for that period."""
    params = {k: v for k, v in dict(type=type, status=status, q=q, **{"from": date_from, "to": date_to}).items() if v}
    _table(_call("GET", "/api/vehicles", params=params), ["vehicle_id", "brand", "model", "type", "rental_rate", "seating_capacity", "current_status", "plate_number"])


@vehicles.command("add")
def vehicles_add(plate: str, brand: str, model: str, type: str, rate: float, transmission: str = "Manual", seats: int = 5, fuel: str = "Petrol"):
    """Add a vehicle."""
    v = _call("POST", "/api/vehicles", json=dict(plate_number=plate, brand=brand, model=model, type=type, rental_rate=rate,
                                                 transmission=transmission, seating_capacity=seats, fuel_type=fuel))
    typer.secho(f"Added vehicle #{v['vehicle_id']} {v['brand']} {v['model']}", fg="green")


@customers.command("list")
def customers_list(q: str = None):
    """List or search customers."""
    _table(_call("GET", "/api/customers", params={"q": q} if q else None), ["customer_id", "name", "email", "phone", "rental_count"])


@customers.command("add")
def customers_add(name: str, email: str, phone: str, license: str, address: str):
    """Register a customer."""
    c = _call("POST", "/api/customers", json=dict(name=name, email=email, phone=phone, driver_license=license, address=address))
    typer.secho(f"Registered customer #{c['customer_id']} {c['name']}", fg="green")


@rentals.command("list")
def rentals_list(status: str = None):
    """List rentals."""
    _table(_call("GET", "/api/rentals", params={"status": status} if status else None)[:50],
           ["rental_id", "customer_name", "vehicle_model", "rental_date", "return_date", "total_amount", "status"])


@rentals.command("create")
def rentals_create(customer: int = typer.Option(..., help="customer id"), vehicle: int = typer.Option(..., help="vehicle id"), date_from: str = typer.Option(..., "--from"), date_to: str = typer.Option(..., "--to")):
    """Create a rental (double bookings are rejected by the server)."""
    r = _call("POST", "/api/rentals", json=dict(customer_id=customer, vehicle_id=vehicle, rental_date=date_from, return_date=date_to))
    typer.secho(f"Rental #{r['rental_id']} {r['status']}: {r['vehicle_brand']} {r['vehicle_model']}, {r['days']} day(s), total ₹{r['total_amount']:,.0f}", fg="green")


@rentals.command("return")
def rentals_return(rental_id: int, on: str = typer.Option(None, "--on", help="actual return date YYYY-MM-DD"), damage: str = None):
    """Return a vehicle."""
    r = _call("POST", f"/api/rentals/{rental_id}/return", json=dict(actual_return_date=on, damage_reported=bool(damage), damage_notes=damage))
    typer.secho(f"Rental #{rental_id} {r['status']}; late fee ₹{r['late_fee']:,.0f}", fg="green")


@payments.command("add")
def payments_add(rental_id: int, amount: float, method: str = "UPI"):
    """Record a (simulated) payment."""
    p = _call("POST", "/api/payments", json=dict(rental_id=rental_id, amount=amount, payment_method=method))
    typer.secho(f"Payment recorded (simulated). Outstanding: ₹{p['outstanding_after']:,.2f}", fg="green")


@ai.command("search")
def ai_search(query: str):
    """Natural-language vehicle search."""
    r = _call("POST", "/api/ai/search", json={"query": query})
    typer.echo(f"mode={r['mode']}  filters={json.dumps({k: v for k, v in r['filters'].items() if v is not None})}")
    typer.echo(f"dates {r['resolved_dates']['from']} -> {r['resolved_dates']['to']}  ({r['count']} results)")
    _table(r["results"][:15], ["vehicle_id", "brand", "model", "type", "rental_rate", "seating_capacity", "transmission"])


@ai.command("recommend")
def ai_recommend(budget: float = None, passengers: int = None, days: int = 1, type: str = None, transmission: str = None):
    """Ranked vehicle recommendations with a transparent score."""
    r = _call("POST", "/api/ai/recommendations", json=dict(budget_per_day=budget, passengers=passengers, days=days, type=type, transmission=transmission))
    for i, x in enumerate(r["results"], 1):
        v = x["vehicle"]
        typer.echo(f"{i}. {v['brand']} {v['model']}  score {x['match_score']}/100  ₹{x['estimated_total']:,.0f}\n   {x['explanation']}")
    if r.get("note"):
        typer.secho(r["note"], fg="yellow")


@ai.command("insights")
def ai_insights():
    """Generate the AI business report."""
    r = _call("GET", "/api/ai/business-insights")
    typer.secho(f"[{r['mode']}] {r['report']['summary']}", bold=True)
    for i in r["report"]["insights"]:
        typer.echo(f" - {i['title']}: {i['detail']}")
    typer.secho("Recommendations", bold=True)
    for x in r["report"]["recommendations"]:
        typer.echo(f" * {x}")


if __name__ == "__main__":
    app()
