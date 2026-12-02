"""Validated contracts for every AI request, LLM output and AI response."""
from datetime import date
from typing import Literal

from pydantic import BaseModel, Field, model_validator

from app.ai.date_resolver import DatePhrase
from app.schemas.common import FuelType, Transmission, VehicleType

AIMode = Literal["ai", "rule_based"]


# ---------------------------------------------------------------- smart search
class SearchFilters(BaseModel):
    """What the LLM (or the rule parser) must produce. Validated before any query runs."""
    vehicle_types: list[VehicleType] = Field(default_factory=list, max_length=7)
    max_daily_rate: float | None = Field(default=None, gt=0, le=100000)
    min_daily_rate: float | None = Field(default=None, ge=0, le=100000)
    min_seats: int | None = Field(default=None, ge=1, le=60)
    transmission: Transmission | None = None
    fuel_type: FuelType | None = None
    brand: str | None = Field(default=None, max_length=30)
    date_phrase: DatePhrase = "none"
    start_date: date | None = None
    end_date: date | None = None
    duration_days: int | None = Field(default=None, ge=1, le=90)
    sort: Literal["price_asc", "price_desc", "seats_desc", "popularity"] = "price_asc"

    @model_validator(mode="after")
    def _ranges(self):
        if self.min_daily_rate and self.max_daily_rate and self.min_daily_rate > self.max_daily_rate:
            self.min_daily_rate, self.max_daily_rate = self.max_daily_rate, self.min_daily_rate
        if self.start_date and self.end_date and self.end_date < self.start_date:
            self.end_date = self.start_date
        return self


class SearchRequest(BaseModel):
    query: str = Field(min_length=2, max_length=300)


# ------------------------------------------------------------- recommendations
class RecommendationRequest(BaseModel):
    budget_per_day: float = Field(gt=0, le=100000)
    passengers: int = Field(ge=1, le=60)
    duration_days: int = Field(default=1, ge=1, le=90)
    start_date: date | None = None
    vehicle_type: VehicleType | None = None
    transmission: Transmission | None = None
    customer_id: int | None = Field(default=None, gt=0)
    top_n: int = Field(default=5, ge=1, le=50)
    explain: bool = True              # False = scores only (used for sorting lists); no LLM call


class Explanations(BaseModel):
    class Item(BaseModel):
        vehicle_id: int
        explanation: str = Field(max_length=400)
    items: list[Item]
    summary: str = Field(max_length=500)


# -------------------------------------------------------------------- pricing
class PricingRequest(BaseModel):
    vehicle_ids: list[int] | None = Field(default=None, max_length=100)
    vehicle_type: VehicleType | None = None


class PricingNarratives(BaseModel):
    class Item(BaseModel):
        vehicle_id: int
        reasoning: str = Field(max_length=500)
    items: list[Item]


# ---------------------------------------------------------- business insights
class Insight(BaseModel):
    title: str = Field(max_length=120)
    detail: str = Field(max_length=600)
    category: Literal["revenue", "fleet", "customers", "maintenance", "operations"]
    severity: Literal["positive", "neutral", "warning"]


class Recommendation(BaseModel):
    action: str = Field(max_length=200)
    rationale: str = Field(max_length=500)
    priority: Literal["high", "medium", "low"]


class BusinessReport(BaseModel):
    summary: str = Field(max_length=1200)
    insights: list[Insight] = Field(min_length=1, max_length=10)
    recommendations: list[Recommendation] = Field(min_length=1, max_length=8)


# ----------------------------------------------------------------- assistant
class ChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=1500)


class ChatRequest(BaseModel):
    messages: list[ChatMessage] = Field(min_length=1, max_length=30)
    customer_id: int | None = Field(default=None, gt=0)

    @model_validator(mode="after")
    def _last_is_user(self):
        if self.messages[-1].role != "user":
            raise ValueError("The last message must come from the user")
        return self


class ToolVehicleArgs(BaseModel):
    vehicle_id: int = Field(gt=0)
    start_date: date
    end_date: date

    @model_validator(mode="after")
    def _d(self):
        if self.end_date < self.start_date:
            raise ValueError("end_date before start_date")
        return self


class ToolDraftArgs(ToolVehicleArgs):
    customer_id: int | None = Field(default=None, gt=0)
