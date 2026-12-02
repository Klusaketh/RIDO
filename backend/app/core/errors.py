"""Domain errors raised by services and mapped to consistent JSON by main.py."""


class AppError(Exception):
    status_code = 400
    code = "bad_request"

    def __init__(self, message: str, details: dict | None = None):
        super().__init__(message)
        self.message = message
        self.details = details or {}


class NotFound(AppError):
    status_code = 404
    code = "not_found"


class CustomerNotFound(NotFound):
    """The portal turns this into "please sign in again": the token outlived the account."""


class Conflict(AppError):
    status_code = 409
    code = "conflict"


class BookingConflict(Conflict):
    code = "booking_conflict"


class BusinessRuleViolation(AppError):
    status_code = 422
    code = "business_rule"


class Forbidden(AppError):
    status_code = 403
    code = "forbidden"


class Unauthorized(AppError):
    status_code = 401
    code = "unauthorized"
