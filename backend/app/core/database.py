"""Database engine and the unit-of-work helper.

Services open ONE transaction per business operation with `transaction()`;
repositories receive the open connection and only run SQL.
"""
from contextlib import contextmanager
from typing import Iterator

from sqlalchemy import create_engine, text
from sqlalchemy.engine import Connection, Engine

from app.core.config import get_settings

_engine: Engine | None = None


def get_engine() -> Engine:
    global _engine
    if _engine is None:
        _engine = create_engine(
            get_settings().database_url,
            pool_size=5,
            max_overflow=5,
            pool_pre_ping=True,      # survive Supabase/pooler idle disconnects
            pool_recycle=300,
            connect_args={"connect_timeout": 10},   # a stalled network becomes a clear 503, not a hang
        )
    return _engine


@contextmanager
def transaction() -> Iterator[Connection]:
    """BEGIN ... COMMIT, or ROLLBACK if anything inside raises."""
    with get_engine().begin() as conn:
        yield conn


@contextmanager
def read_only() -> Iterator[Connection]:
    with get_engine().connect() as conn:
        yield conn


def ping() -> bool:
    try:
        with read_only() as conn:
            conn.execute(text("SELECT 1"))
        return True
    except Exception:
        return False
