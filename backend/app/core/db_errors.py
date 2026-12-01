from sqlalchemy.exc import IntegrityError
from .errors import Conflict, AppError


def translate(e: IntegrityError, context: str = "record") -> AppError:
    """Map PostgreSQL integrity errors to friendly domain errors."""
    code = getattr(getattr(e, "orig", None), "sqlstate", None)
    detail = str(getattr(e, "orig", e))
    if code == "23505":
        field = "value"
        for f in ("email", "driver_license", "plate_number"):
            if f in detail:
                field = f.replace("_", " ")
        return Conflict(f"A {context} with this {field} already exists")
    if code == "23503":
        return Conflict(f"This {context} is referenced by other records (e.g. rental history) and cannot be removed")
    if code == "23P01":
        return Conflict("Vehicle already booked for these dates")
    if code == "23514":
        return AppError(f"Invalid value for {context}", 422, "validation_error")
    return AppError("Database constraint violated", 400, "db_error")
