from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
import jwt
from ..core.errors import AppError
from ..core.security import decode_token

bearer = HTTPBearer(auto_error=False)


def get_current_admin(cred: HTTPAuthorizationCredentials | None = Depends(bearer)) -> str:
    if cred is None:
        raise AppError("Authentication required", 401, "unauthorized")
    try:
        return decode_token(cred.credentials)["sub"]
    except jwt.PyJWTError:
        raise AppError("Invalid or expired token", 401, "unauthorized")
