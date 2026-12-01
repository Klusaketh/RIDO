from decimal import Decimal
from typing import Any
from sqlalchemy import Connection, text


def _clean(row: dict) -> dict:
    return {k: (float(v) if isinstance(v, Decimal) else v) for k, v in row.items()}


def rows(c: Connection, sql: str, **params: Any) -> list[dict]:
    return [_clean(dict(r)) for r in c.execute(text(sql), params).mappings().all()]


def one(c: Connection, sql: str, **params: Any) -> dict | None:
    r = c.execute(text(sql), params).mappings().first()
    return _clean(dict(r)) if r else None


def execute(c: Connection, sql: str, **params: Any) -> int:
    return c.execute(text(sql), params).rowcount


def scalar(c: Connection, sql: str, **params: Any) -> Any:
    v = c.execute(text(sql), params).scalar()
    return float(v) if isinstance(v, Decimal) else v
