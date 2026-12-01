from fastapi import APIRouter, Depends, Request
from ...core.database import get_db
from ...core.errors import AppError
from ...core.limiter import limiter
from ...core.security import verify_password, create_token
from ...middleware.dependencies import get_current_admin
from ...repositories import admin_repository as repo
from ...schemas.models import LoginIn

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post("/login")
@limiter.limit("20/minute")
def login(request: Request, body: LoginIn, c=Depends(get_db)):
    admin = repo.get_by_email(c, body.email)
    if not admin or not verify_password(body.password, admin["password_hash"]):
        raise AppError("Invalid email or password", 401, "unauthorized")
    return {"access_token": create_token(admin["email"]), "token_type": "bearer", "email": admin["email"]}


@router.get("/me")
def me(admin: str = Depends(get_current_admin)):
    return {"email": admin}
