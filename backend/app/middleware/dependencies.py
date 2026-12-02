"""FastAPI dependencies: DB connection and the admin guard."""
from typing import Iterator

import jwt
from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.engine import Connection

from app.core.database import read_only
from app.core.errors import Forbidden, Unauthorized
from app.core.security import decode_token

bearer = HTTPBearer(auto_error=False)


def get_db() -> Iterator[Connection]:
    """Read-only connection for GET endpoints. Writes go through service-level transactions."""
    with read_only() as conn:
        yield conn


def _claims(creds: HTTPAuthorizationCredentials | None) -> dict:
    if creds is None or creds.scheme.lower() != "bearer":
        raise Unauthorized("Missing bearer token")
    try:
        return decode_token(creds.credentials)
    except jwt.ExpiredSignatureError:
        raise Unauthorized("Session expired, please log in again")
    except jwt.InvalidTokenError:
        raise Unauthorized("Invalid token")


def get_current_admin(creds: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict:
    payload = _claims(creds)
    if payload.get("role") != "admin":
        raise Forbidden("Admin access required")
    return {"admin_id": int(payload["sub"]), "email": payload.get("email"), "role": "admin"}


def get_current_customer(creds: HTTPAuthorizationCredentials | None = Depends(bearer)) -> int:
    """Returns the customer_id from the signed token: the ONLY source of identity in the portal."""
    payload = _claims(creds)
    if payload.get("role") != "customer":
        raise Forbidden("Customer login required")
    return int(payload["sub"])
