"""One login for both roles (admin, customer), plus customer self-registration."""
import logging

from app.core.database import read_only, transaction
from app.core.errors import Conflict, NotFound, Unauthorized
from app.core.security import create_access_token, hash_password, verify_password
from app.repositories import admin_repository as admins
from app.repositories import customer_repository as customers
from app.schemas.entities import RegisterRequest

log = logging.getLogger("rental.auth")

# Compared against when the email is unknown, so response time doesn't reveal which emails exist.
_DUMMY_HASH = hash_password("timing-equaliser-not-a-real-password")


def _token(subject_id: int, email: str, role: str, name: str | None = None) -> dict:
    token, expires_in = create_access_token(subject_id, email, role)
    return {"access_token": token, "token_type": "bearer", "expires_in": expires_in,
            "email": email, "role": role, "name": name}


def login(email: str, password: str) -> dict:
    with read_only() as conn:
        admin = admins.get_by_email(conn, email)
        customer = None if admin else customers.get_account(conn, email)
    found = admin or customer
    ok = verify_password(password, found["password_hash"] if found else _DUMMY_HASH)
    if not found or not ok:
        log.info("failed login")                # never log the email/password
        raise Unauthorized("Invalid email or password")
    if admin:
        return _token(admin["admin_id"], admin["email"], "admin")
    return _token(found["customer_id"], found["email"], "customer", found["name"])


def register(data: RegisterRequest) -> dict:
    """Creates a NEW customer only. An email the desk already registered is refused: without email
    verification, letting anyone claim it would expose that person's rental history."""
    password_hash = hash_password(data.password)
    with transaction() as conn:
        if customers.email_taken(conn, data.email):
            raise Conflict("This email is already registered. Sign in, or ask the rental desk to set your password")
        c = customers.create(conn, data.model_dump(exclude={"password"}))
        customers.set_account(conn, c["customer_id"], password_hash)
    return _token(c["customer_id"], c["email"], "customer", c["name"])


def set_customer_password(customer_id: int, password: str) -> None:
    """Admin action: gives an existing customer portal access, or resets their password."""
    password_hash = hash_password(password)
    with transaction() as conn:
        if customers.get(conn, customer_id) is None:
            raise NotFound(f"Customer #{customer_id} not found")
        customers.set_account(conn, customer_id, password_hash)
