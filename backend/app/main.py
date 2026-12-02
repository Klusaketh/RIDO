"""Tier 2 entry point: FastAPI app, CORS, routers and consistent JSON errors."""
import logging
import threading
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse
from slowapi.errors import RateLimitExceeded
from sqlalchemy.exc import IntegrityError, OperationalError

from app.ai.llm_client import get_llm
from app.api.routes import ai, auth, customers, maintenance, payments, portal, rentals, reports, vehicles
from app.core.config import get_settings, today
from app.core.database import ping, warm_up
from app.core.errors import AppError
from app.middleware.dependencies import get_current_admin
from app.middleware.rate_limit import limiter

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("rental")
settings = get_settings()


@asynccontextmanager
async def lifespan(_: FastAPI):
    threading.Thread(target=warm_up, daemon=True).start()       # don't delay start-up (or Render's health check)
    yield


app = FastAPI(title="RIDO Vehicle Rental API", version="1.0.0", lifespan=lifespan,
              description="Tier 2 (application layer) of the 3-tier Vehicle Rental Management System.")
app.state.limiter = limiter
app.add_middleware(GZipMiddleware, minimum_size=1000)
app.add_middleware(CORSMiddleware, allow_origins=settings.cors_origin_list, allow_credentials=False,
                   allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
                   allow_headers=["Authorization", "Content-Type"])


def _err(status: int, code: str, message: str, details=None) -> JSONResponse:
    return JSONResponse(status_code=status, content={"error": {"code": code, "message": message, "details": details or {}}})


@app.exception_handler(AppError)
async def app_error(_: Request, e: AppError):
    return _err(e.status_code, e.code, e.message, e.details)


@app.exception_handler(RequestValidationError)
async def validation_error(_: Request, e: RequestValidationError):
    errs = [{"field": ".".join(str(p) for p in x["loc"][1:]), "message": x["msg"]} for x in e.errors()]
    first = errs[0] if errs else {"field": "", "message": "Invalid input"}
    msg = f"{first['field']}: {first['message']}" if first["field"] else first["message"]
    return _err(422, "validation_error", msg, {"errors": errs})


@app.exception_handler(IntegrityError)
async def integrity_error(_: Request, e: IntegrityError):
    state = getattr(e.orig, "sqlstate", None)
    constraint = getattr(getattr(e.orig, "diag", None), "constraint_name", None) or ""
    if state == "23P01":
        return _err(409, "booking_conflict", "Vehicle already booked for these dates")
    if state == "23505":
        field = {"customers_email_key": "email", "customers_driver_license_key": "driver license",
                 "vehicles_plate_number_key": "plate number"}.get(constraint, "value")
        return _err(409, "duplicate", f"A record with this {field} already exists")
    if state == "23503":
        return _err(409, "in_use", "This record is referenced by other records")
    if state == "23514":
        return _err(422, "constraint", f"Value rejected by database rule ({constraint})")
    log.error("integrity error %s", state)
    return _err(409, "integrity", "The change conflicts with existing data")


@app.exception_handler(OperationalError)
async def db_down(_: Request, e: OperationalError):
    log.error("database unavailable: %s", type(e.orig).__name__)
    return _err(503, "database_unavailable", "Database is temporarily unavailable, please retry")


@app.exception_handler(RateLimitExceeded)
async def rate_limited(_: Request, e: RateLimitExceeded):
    return _err(429, "rate_limited", f"Too many requests ({e.detail}); slow down")


@app.exception_handler(Exception)
async def unhandled(_: Request, e: Exception):
    log.exception("unhandled error: %s", type(e).__name__)
    return _err(500, "internal_error", "Something went wrong on our side")


@app.get("/api/health", tags=["system"])
def health():
    db = ping()
    llm = get_llm()
    return {"status": "ok" if db else "degraded", "database": "up" if db else "down",
            "ai": {"configured": llm.available, "model": llm.model,
                   "mode": "ai" if llm.available else "rule_based"}, "today": today().isoformat()}


@app.get("/", include_in_schema=False)
def root():
    return {"service": "RIDO Vehicle Rental API", "docs": "/docs", "health": "/api/health"}


protected = [Depends(get_current_admin)]
app.include_router(auth.router, prefix="/api")
app.include_router(portal.router, prefix="/api")          # every route requires a customer token
for r in (vehicles.router, customers.router, rentals.router, payments.router, maintenance.router,
          reports.router, ai.router):
    app.include_router(r, prefix="/api", dependencies=protected)


@app.get("/api/settings", tags=["system"], dependencies=protected)
def system_settings():
    s = get_settings()
    return {"timezone": s.timezone, "currency": "INR", "late_fee_multiplier": s.late_fee_multiplier,
            "jwt_expire_minutes": s.jwt_expire_minutes, "ai": get_llm().status(),
            "cors_origins": s.cors_origin_list, "payments": "SIMULATED (no real gateway)",
            "architecture": ["Tier 1: React + Vite (Vercel)", "Tier 2: FastAPI (Render)",
                             "Tier 3: PostgreSQL (Supabase)"]}
