from datetime import date
from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, Field
from ...ai import business_insights, llm_client, pricing, recommendation, rental_assistant, smart_search
from ...core.database import get_db
from ...core.limiter import limiter
from ...middleware.dependencies import get_current_admin

router = APIRouter(prefix="/api/ai", tags=["ai"], dependencies=[Depends(get_current_admin)])


class SearchIn(BaseModel):
    query: str = Field(min_length=2, max_length=300)


class PricingIn(BaseModel):
    vehicle_id: int | None = None
    days: int | None = Field(default=None, ge=1, le=90)


@router.get("/status")
def status():
    return llm_client.llm_status()


@router.post("/chat")
@limiter.limit("30/minute")
def chat(request: Request, body: rental_assistant.ChatIn, c=Depends(get_db)):
    return rental_assistant.chat(c, body)


@router.post("/recommendations")
@limiter.limit("60/minute")
def recommendations(request: Request, body: recommendation.RecommendationIn, c=Depends(get_db)):
    return recommendation.recommend(c, body)


@router.post("/search")
@limiter.limit("60/minute")
def search(request: Request, body: SearchIn, c=Depends(get_db)):
    return smart_search.smart_search(c, body.query)


@router.post("/pricing")
@limiter.limit("30/minute")
def pricing_suggestions(request: Request, body: PricingIn, c=Depends(get_db)):
    return pricing.pricing_suggestions(c, body.vehicle_id, body.days)


@router.get("/business-insights")
@limiter.limit("15/minute")
def insights(request: Request, c=Depends(get_db)):
    return business_insights.generate_report(c)
