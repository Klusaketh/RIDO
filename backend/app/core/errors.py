class AppError(Exception):
    """Domain error that maps cleanly to an HTTP status code."""

    def __init__(self, message: str, status_code: int = 400, code: str = "bad_request"):
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.code = code


class NotFound(AppError):
    def __init__(self, what: str = "Resource"):
        super().__init__(f"{what} not found", 404, "not_found")


class Conflict(AppError):
    def __init__(self, message: str):
        super().__init__(message, 409, "conflict")
