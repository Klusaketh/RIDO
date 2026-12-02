"""Customer self-service API. The customer is always the one in the token, never a request parameter."""
from datetime import date

from fastapi import APIRouter, Depends, Query, Request

from app.middleware.dependencies import get_current_customer
from app.middleware.rate_limit import AI_LIMIT, limiter
from app.schemas.ai import ChatRequest, RecommendationRequest, SearchRequest
from app.schemas.common import VehicleType
from app.schemas.entities import CustomerOut, PortalBooking, PortalVehicle, RentalCreatedOut, RentalOut
from app.services import portal_service

router = APIRouter(prefix="/portal", tags=["customer portal"], dependencies=[Depends(get_current_customer)])


@router.get("/me", response_model=CustomerOut)
def me(customer_id: int = Depends(get_current_customer)):
    return portal_service.profile(customer_id)


@router.get("/vehicles", response_model=list[PortalVehicle])
def vehicles(start: date = Query(alias="from"), end: date = Query(alias="to"), type: VehicleType | None = None):
    """Only vehicles that are genuinely free for the whole period, with the total price."""
    return portal_service.free_vehicles(start, end, type)


@router.get("/rentals", response_model=list[RentalOut])
def my_rentals(customer_id: int = Depends(get_current_customer)):
    return portal_service.my_rentals(customer_id)


@router.post("/rentals", response_model=RentalCreatedOut, status_code=201)
def book(body: PortalBooking, customer_id: int = Depends(get_current_customer)):
    return portal_service.book(customer_id, body)


@router.post("/rentals/{rental_id}/cancel", response_model=RentalOut)
def cancel(rental_id: int, customer_id: int = Depends(get_current_customer)):
    return portal_service.cancel(customer_id, rental_id)


@router.get("/rentals/{rental_id}/invoice")
def invoice(rental_id: int, customer_id: int = Depends(get_current_customer)):
    return portal_service.invoice(customer_id, rental_id)


@router.post("/search")
@limiter.limit(AI_LIMIT)
def search(request: Request, body: SearchRequest):
    return portal_service.search(body.query)


@router.post("/recommendations")
@limiter.limit(AI_LIMIT)
def recommendations(request: Request, body: RecommendationRequest, customer_id: int = Depends(get_current_customer)):
    return portal_service.recommend(customer_id, body)


@router.post("/chat")
@limiter.limit(AI_LIMIT)
def chat(request: Request, body: ChatRequest, customer_id: int = Depends(get_current_customer)):
    return portal_service.chat(customer_id, body)
