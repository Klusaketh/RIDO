"""Database engine and the unit-of-work helpers.

Services open ONE transaction per business operation with `transaction()`;
repositories receive the open connection and only run SQL.

The database may be far away (one round trip can cost 70-200 ms), so round trips are the thing to save:
reads run in autocommit (no BEGIN/ROLLBACK), connections are opened ahead of time, only idle ones are
checked before use, and independent reads run side by side with `parallel()`.
"""
import logging
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from typing import Any, Callable, Iterator

from sqlalchemy import create_engine, event, text
from sqlalchemy.engine import Connection, Engine
from sqlalchemy.exc import DisconnectionError

from app.core.config import get_settings

log = logging.getLogger("rental.db")
POOL_SIZE = 6
IDLE_CHECK_SECONDS = 45
_engine: Engine | None = None
_workers = ThreadPoolExecutor(max_workers=POOL_SIZE, thread_name_prefix="db-read")


def get_engine() -> Engine:
    global _engine
    if _engine is None:
        _engine = create_engine(
            get_settings().database_url,
            pool_size=POOL_SIZE,
            max_overflow=4,          # Supabase's free session pooler allows 15 connections in total
            pool_recycle=1800,
            connect_args={"connect_timeout": 10, "keepalives": 1, "keepalives_idle": 30,
                          "keepalives_interval": 10, "keepalives_count": 3},
        )

        @event.listens_for(_engine, "checkout")
        def _check_if_idle(dbapi_conn, record, _proxy):
            """Ping only connections that sat idle; SQLAlchemy replaces a dead one and retries by itself."""
            if time.monotonic() - record.info.get("used", 0) > IDLE_CHECK_SECONDS and "used" in record.info:
                try:
                    with dbapi_conn.cursor() as cur:
                        cur.execute("SELECT 1")
                    dbapi_conn.rollback()
                except Exception as e:
                    raise DisconnectionError() from e

        @event.listens_for(_engine, "checkin")
        def _remember_use(_dbapi_conn, record):
            record.info["used"] = time.monotonic()
    return _engine


@contextmanager
def transaction() -> Iterator[Connection]:
    """BEGIN ... COMMIT, or ROLLBACK if anything inside raises."""
    with get_engine().begin() as conn:
        yield conn


@contextmanager
def read_only() -> Iterator[Connection]:
    with get_engine().connect().execution_options(isolation_level="AUTOCOMMIT") as conn:
        yield conn


def parallel(*reads: Callable[[Connection], Any]) -> list[Any]:
    """Run independent reads at the same time, each on its own connection. Results keep the given order."""
    def run(fn):
        with read_only() as conn:
            return fn(conn)
    return [f.result() for f in [_workers.submit(run, fn) for fn in reads]]


def warm_up() -> None:
    """Open the pool's connections now: a first connection costs several round trips (TCP, TLS, login)."""
    try:
        parallel(*[lambda c: c.execute(text("SELECT pg_sleep(0.3)"))] * POOL_SIZE)
    except Exception as e:
        log.warning("database warm-up failed: %s", type(e).__name__)


def ping() -> bool:
    try:
        with read_only() as conn:
            conn.execute(text("SELECT 1"))
        return True
    except Exception:
        return False
