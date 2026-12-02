"""Customer self-service. Every function takes the customer_id from the verified token, and every
rental lookup checks ownership. Someone else's rental answers 404, so ids can't be probed."""
from datetime import date

from app.ai import recommendation, rental_assistant, smart_search
from app.core.config import today
from app.core.errors import BookingConflict, BusinessRuleViolation, NotFound
from app.schemas.ai import ChatRequest, RecommendationRequest
from app.schemas.entities import PortalBooking, RentalCreate
from app.services import availability_service, billing_service, fleet_service, rental_service

TAKEN = "Sorry, this vehicle is no longer free for those dates. Please pick another vehicle or other dates"


def _check_period(start: date, end: date) -> None:
    if start < today():
        raise BusinessRuleViolation("Pick-up date cannot be in the past")
    if end < start:
        raise BusinessRuleViolation("Return date must be on or after the pick-up date")
    if (end - start).days > 90:
        raise BusinessRuleViolation("A single rental cannot exceed 90 days")


def profile(customer_id: int) -> dict:
    return fleet_service.get_customer(customer_id)


def free_vehicles(start: date, end: date, vehicle_type: str | None) -> list[dict]:
    _check_period(start, end)
    rows = availability_service.search(start=start, end=end, type=vehicle_type)
    by_demand = sorted(rows, key=lambda v: (-int(v["total_rentals"] or 0), v["vehicle_id"]))
    rank = {v["vehicle_id"]: i for i, v in enumerate(by_demand, 1)}
    return [{**v, "popularity_rank": rank[v["vehicle_id"]],
             "estimate": billing_service.quote(v["rental_rate"], start, end)} for v in rows]


def book(customer_id: int, data: PortalBooking) -> dict:
    _check_period(data.rental_date, data.return_date)
    try:
        return rental_service.create_booking(RentalCreate(customer_id=customer_id, **data.model_dump()),
                                             self_service=True)
    except BookingConflict:
        raise BookingConflict(TAKEN) from None      # drop details: they describe other people's bookings


def my_rentals(customer_id: int) -> list[dict]:
    return rental_service.customer_history(customer_id)


def _require_own(customer_id: int, rental_id: int) -> None:
    if rental_service.get_rental(rental_id)["customer_id"] != customer_id:
        raise NotFound(f"Rental #{rental_id} not found")      # same answer as a rental that doesn't exist


def cancel(customer_id: int, rental_id: int) -> dict:
    _require_own(customer_id, rental_id)
    return rental_service.cancel(rental_id)["rental"]


def invoice(customer_id: int, rental_id: int) -> dict:
    _require_own(customer_id, rental_id)
    return billing_service.invoice(rental_id)


PUBLIC_FIELDS = ("vehicle_id", "brand", "model", "type", "rental_rate", "transmission", "seating_capacity", "fuel_type")


def _public(v: dict) -> dict:
    """Allow-list: plate numbers, service dates and booking counts stay internal."""
    return {**{k: v[k] for k in PUBLIC_FIELDS}, "rental_rate": float(v["rental_rate"])}


def search(query: str) -> dict:
    out = smart_search.smart_search(query)
    out["results"] = [{**_public(v), "estimate": v["estimate"]} for v in out["results"]]
    return out


def recommend(customer_id: int, req: RecommendationRequest) -> dict:
    out = recommendation.recommend(req.model_copy(update={"customer_id": customer_id}))
    out["recommendations"] = [{**r, "vehicle": _public(r["vehicle"])} for r in out["recommendations"]]
    return out


def chat(customer_id: int, req: ChatRequest) -> dict:
    out = rental_assistant.chat(req.model_copy(update={"customer_id": customer_id}), portal=True)
    for v in [*out["vehicles"], *([out["draft"]["vehicle"]] if out["draft"] else [])]:
        v.pop("plate_number", None)
    return out
