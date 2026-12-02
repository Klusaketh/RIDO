from fastapi import APIRouter, Request

from app.ai import business_insights, pricing, recommendation, rental_assistant, smart_search
from app.ai.llm_client import get_llm
from app.middleware.rate_limit import AI_LIMIT, limiter
from app.schemas.ai import ChatRequest, PricingRequest, RecommendationRequest, SearchRequest

router = APIRouter(prefix="/ai", tags=["ai"])


@router.get("/status")
def status():
    return get_llm().status()


@router.post("/chat")
@limiter.limit(AI_LIMIT)
def chat(request: Request, body: ChatRequest):
    return rental_assistant.chat(body)


@router.post("/recommendations")
@limiter.limit(AI_LIMIT)
def recommendations(request: Request, body: RecommendationRequest):
    return recommendation.recommend(body)


@router.post("/search")
@limiter.limit(AI_LIMIT)
def search(request: Request, body: SearchRequest):
    return smart_search.smart_search(body.query)


@router.post("/pricing")
@limiter.limit(AI_LIMIT)
def pricing_suggestions(request: Request, body: PricingRequest | None = None):
    return pricing.suggest(body or PricingRequest())


@router.get("/business-insights")
@limiter.limit(AI_LIMIT)
def insights(request: Request):
    return business_insights.generate()
