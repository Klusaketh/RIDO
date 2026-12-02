"""Request/response models for the five document entities + auth."""
from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, EmailStr, Field, field_validator, model_validator

from app.schemas.common import (
    FuelType, IssueType, MaintenanceStatus, ORMModel, PaymentMethod, PaymentStatus,
    RentalStatus, Transmission, VehicleStatus, VehicleType,
)

# ----------------------------------------------------------------- auth
class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    email: str
    role: Literal["admin", "customer"]
    name: str | None = None


class Calculation(BaseModel):
    daily_rate: float
    days: int
    total_amount: float
    formula: str
    late_fee_per_day: float | None = None


# ------------------------------------------------------------- vehicles
PLATE_PATTERN = r"^[A-Z]{2}[ -]?[0-9]{1,2}[ -]?[A-Z]{0,3}[ -]?[0-9]{1,4}$"


class VehicleBase(BaseModel):
    plate_number: str = Field(min_length=4, max_length=20)
    model: str = Field(min_length=1, max_length=80)
    brand: str = Field(min_length=1, max_length=60)
    type: VehicleType
    rental_rate: float = Field(gt=0, le=100000, description="INR per day")
    transmission: Transmission
    seating_capacity: int = Field(ge=1, le=60)
    fuel_type: FuelType = "Petrol"
    last_service_date: date | None = None
    next_service_due: date | None = None

    @field_validator("plate_number")
    @classmethod
    def _plate(cls, v: str) -> str:
        import re
        v = v.strip().upper()
        if not re.match(PLATE_PATTERN, v):
            raise ValueError("Plate number must look like an Indian registration, e.g. TS09EA1234")
        return v


class VehicleCreate(VehicleBase):
    pass


class VehicleUpdate(BaseModel):
    plate_number: str | None = Field(default=None, min_length=4, max_length=20)
    model: str | None = Field(default=None, min_length=1, max_length=80)
    brand: str | None = Field(default=None, min_length=1, max_length=60)
    type: VehicleType | None = None
    rental_rate: float | None = Field(default=None, gt=0, le=100000)
    transmission: Transmission | None = None
    seating_capacity: int | None = Field(default=None, ge=1, le=60)
    fuel_type: FuelType | None = None
    last_service_date: date | None = None
    next_service_due: date | None = None

    @field_validator("plate_number")
    @classmethod
    def _plate(cls, v: str | None) -> str | None:
        return None if v is None else VehicleBase._plate(v)  # type: ignore[arg-type]


class RateUpdate(BaseModel):
    rental_rate: float = Field(gt=0, le=100000)
    confirm: bool = Field(description="Must be true: an admin explicitly approves the new price")
    reason: str | None = Field(default=None, max_length=300)


class VehicleOut(ORMModel):
    vehicle_id: int
    plate_number: str
    model: str
    brand: str
    type: VehicleType
    rental_rate: float
    transmission: Transmission
    seating_capacity: int
    fuel_type: FuelType
    availability_status: VehicleStatus
    last_service_date: date | None
    next_service_due: date | None
    created_at: datetime
    total_rentals: int | None = None
    estimate: Calculation | None = None          # only when the list is filtered by dates


class AvailabilityOut(BaseModel):
    vehicle_id: int
    start: date
    end: date
    available: bool
    conflicts: list[dict]


# ------------------------------------------------------------ customers
class CustomerBase(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    email: EmailStr
    phone: str = Field(pattern=r"^\+?[0-9][0-9 -]{8,16}$")
    driver_license: str = Field(min_length=6, max_length=30)
    address: str | None = Field(default=None, max_length=300)

    @field_validator("driver_license")
    @classmethod
    def _dl(cls, v: str) -> str:
        return v.strip().upper()


class CustomerCreate(CustomerBase):
    pass


class CustomerUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=120)
    email: EmailStr | None = None
    phone: str | None = Field(default=None, pattern=r"^\+?[0-9][0-9 -]{8,16}$")
    driver_license: str | None = Field(default=None, min_length=6, max_length=30)
    address: str | None = Field(default=None, max_length=300)


class CustomerOut(ORMModel):
    customer_id: int
    name: str
    email: str
    phone: str
    driver_license: str
    address: str | None
    created_at: datetime
    total_rentals: int | None = None
    total_spent: float | None = None


# -------------------------------------------------------------- rentals
class RentalCreate(BaseModel):
    customer_id: int = Field(gt=0)
    vehicle_id: int = Field(gt=0)
    rental_date: date
    return_date: date

    @model_validator(mode="after")
    def _dates(self):
        if self.return_date < self.rental_date:
            raise ValueError("return_date must be on or after rental_date")
        if (self.return_date - self.rental_date).days > 90:
            raise ValueError("A single rental cannot exceed 90 days")
        return self


class QuoteRequest(BaseModel):
    vehicle_id: int = Field(gt=0)
    rental_date: date
    return_date: date

    @model_validator(mode="after")
    def _dates(self):
        if self.return_date < self.rental_date:
            raise ValueError("return_date must be on or after rental_date")
        return self


# ------------------------------------------------------ customer portal
class PortalPassword(BaseModel):
    password: str = Field(min_length=8, max_length=72)

    @field_validator("password")
    @classmethod
    def _bcrypt_limit(cls, v: str) -> str:
        if len(v.encode("utf-8")) > 72:
            raise ValueError("Password is too long (72 bytes maximum)")
        return v


class RegisterRequest(CustomerBase, PortalPassword):
    pass


class PortalVehicle(ORMModel):
    """What a customer may see: no plate number, service history or booking counts."""
    vehicle_id: int
    brand: str
    model: str
    type: VehicleType
    rental_rate: float
    transmission: Transmission
    seating_capacity: int
    fuel_type: FuelType
    estimate: Calculation
    popularity_rank: int | None = None           # 1 = most rented; the counts themselves stay internal


class PortalBooking(BaseModel):
    """No customer_id on purpose: it always comes from the login token."""
    vehicle_id: int = Field(gt=0)
    rental_date: date
    return_date: date


class RentalOut(ORMModel):
    rental_id: int
    customer_id: int
    vehicle_id: int
    customer_name: str
    vehicle_model: str
    vehicle_brand: str
    plate_number: str
    vehicle_type: str
    rental_date: date
    return_date: date
    actual_return_date: date | None
    total_amount: float
    late_fee: float
    status: RentalStatus
    damage_reported: bool
    damage_notes: str | None
    created_at: datetime
    amount_paid: float
    balance_due: float
    is_overdue: bool = False


class RentalCreatedOut(BaseModel):
    rental: RentalOut
    calculation: Calculation


class ReturnRequest(BaseModel):
    actual_return_date: date | None = None
    damage_reported: bool = False
    damage_notes: str | None = Field(default=None, max_length=500)


class ReturnOut(BaseModel):
    rental: RentalOut
    days_late: int
    late_fee: float
    vehicle_status: VehicleStatus
    damage_maintenance_id: int | None = None


# ------------------------------------------------------------- payments
class PaymentCreate(BaseModel):
    rental_id: int = Field(gt=0)
    amount: float = Field(gt=0, le=10_000_000)
    payment_method: PaymentMethod
    payment_status: PaymentStatus = "paid"

    @field_validator("payment_status")
    @classmethod
    def _no_manual_refund(cls, v: str) -> str:
        if v == "refunded":
            raise ValueError("Refunds are created by cancelling a rental, not recorded manually")
        return v


class PaymentOut(ORMModel):
    payment_id: int
    rental_id: int
    amount: float
    payment_date: datetime
    payment_method: PaymentMethod
    payment_status: PaymentStatus
    transaction_ref: str
    customer_name: str | None = None
    vehicle_model: str | None = None
    simulated: bool = True


# ---------------------------------------------------------- maintenance
class MaintenanceBase(BaseModel):
    vehicle_id: int = Field(gt=0)
    service_date: date
    completion_date: date | None = None
    description: str = Field(min_length=3, max_length=500)
    cost: float = Field(ge=0, le=10_000_000)
    status: MaintenanceStatus = "scheduled"
    issue_type: IssueType = "service"

    @model_validator(mode="after")
    def _dates(self):
        if self.completion_date and self.completion_date < self.service_date:
            raise ValueError("completion_date must be on or after service_date")
        return self


class MaintenanceCreate(MaintenanceBase):
    pass


class MaintenanceUpdate(BaseModel):
    service_date: date | None = None
    completion_date: date | None = None
    description: str | None = Field(default=None, min_length=3, max_length=500)
    cost: float | None = Field(default=None, ge=0, le=10_000_000)
    status: MaintenanceStatus | None = None
    issue_type: IssueType | None = None


class MaintenanceOut(ORMModel):
    maintenance_id: int
    vehicle_id: int
    service_date: date
    completion_date: date | None
    description: str
    cost: float
    status: MaintenanceStatus
    issue_type: IssueType
    created_at: datetime
    vehicle_model: str | None = None
    plate_number: str | None = None
