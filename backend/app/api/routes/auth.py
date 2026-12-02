from fastapi import APIRouter, Depends, Request

from app.middleware.dependencies import get_current_admin
from app.middleware.rate_limit import LOGIN_LIMIT, limiter
from app.schemas.entities import LoginRequest, RegisterRequest, TokenOut
from app.services import auth_service

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login", response_model=TokenOut)
@limiter.limit(LOGIN_LIMIT)
def login(request: Request, body: LoginRequest):
    return auth_service.login(body.email, body.password)


@router.post("/register", response_model=TokenOut, status_code=201)
@limiter.limit(LOGIN_LIMIT)
def register(request: Request, body: RegisterRequest):
    """Customer self-registration. Admin accounts can never be created through the API."""
    return auth_service.register(body)


@router.get("/me")
def me(admin: dict = Depends(get_current_admin)):
    return admin
