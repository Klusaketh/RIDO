import logging
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from sqlalchemy import text
from .core.config import get_settings
from .core.database import get_engine
from .core.errors import AppError
from .core.limiter import limiter
from .api.routes import auth, vehicles, customers, rentals, payments, maintenance, reports

get_settings().assert_safe_for_production()
logger = logging.getLogger("rental")
logging.basicConfig(level=logging.INFO)

app = FastAPI(title="Vehicle Rental Management API", version="1.0.0",
              description="Application tier of the 3-tier Vehicle Rental Management System.")
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

app.add_middleware(CORSMiddleware, allow_origins=get_settings().cors_list, allow_credentials=False,
                   allow_methods=["*"], allow_headers=["*"])


@app.exception_handler(AppError)
async def app_error_handler(request: Request, exc: AppError):
    return JSONResponse(status_code=exc.status_code, content={"error": exc.code, "message": exc.message})


@app.exception_handler(RequestValidationError)
async def validation_handler(request: Request, exc: RequestValidationError):
    problems = [f"{'.'.join(str(p) for p in e['loc'] if p != 'body')}: {e['msg']}" for e in exc.errors()]
    return JSONResponse(status_code=422, content={"error": "validation_error", "message": "; ".join(problems)})


@app.exception_handler(Exception)
async def unhandled_handler(request: Request, exc: Exception):
    logger.exception("Unhandled error on %s %s", request.method, request.url.path)  # no request bodies logged
    return JSONResponse(status_code=500, content={"error": "internal_error", "message": "Something went wrong"})


@app.get("/api/health", tags=["system"])
def health():
    from .ai.llm_client import llm_status
    db_ok = True
    try:
        with get_engine().connect() as conn:
            conn.execute(text("SELECT 1"))
    except Exception:
        db_ok = False
    return {"status": "ok" if db_ok else "degraded", "database": db_ok, "ai": llm_status()}


for r in (auth, vehicles, customers, rentals, payments, maintenance, reports):
    app.include_router(r.router)

try:  # AI router registered when the AI package is present
    from .api.routes import ai as ai_routes
    app.include_router(ai_routes.router)
except ImportError:  # pragma: no cover
    pass
