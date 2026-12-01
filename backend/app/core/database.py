from typing import Iterator
from sqlalchemy import create_engine, Connection
from .config import get_settings

_engine = None


def get_engine():
    global _engine
    if _engine is None:
        _engine = create_engine(
            get_settings().sqlalchemy_url,
            pool_size=5,
            max_overflow=5,
            pool_pre_ping=True,
            pool_recycle=300,
            connect_args={"prepare_threshold": None},  # required for Supabase's PgBouncer (transaction pooling)
            hide_parameters=True,   # never put bound values (emails, licence numbers) into error messages/logs
        )
    return _engine


def get_db() -> Iterator[Connection]:
    """One transaction per request: commit on success, roll back on any error."""
    with get_engine().begin() as conn:
        yield conn
