from datetime import date
from typing import Literal
from pydantic import BaseModel, EmailStr, Field, field_validator, model_validator

VehicleType = Literal["Hatchback", "Sedan", "SUV", "MUV", "Bike", "Scooter", "Luxury"]
Transmission = Literal["Manual", "Automatic"]


class LoginIn(BaseModel):
    email: str
    password: str = Field(min_length=1)


class VehicleIn(BaseModel):
    plate_number: str = Field(min_length=4, max_length=20)
    model: str = Field(min_length=1, max_length=60)
    brand: str = Field(min_length=1, max_length=60)
    type: VehicleType
    rental_rate: float = Field(gt=0, le=1_000_000)
    transmission: Transmission
    seating_capacity: int = Field(gt=0, le=60)
    fuel_type: str = "Petrol"
    last_service_date: date | None = None
    next_service_due: date | None = None

    @field_validator("plate_number")
    @classmethod
    def norm_plate(cls, v):
        return v.strip().upper()


class VehicleUpdate(BaseModel):
    plate_number: str | None = Field(default=None, min_length=4, max_length=20)
    model: str | None = None
    brand: str | None = None
    type: VehicleType | None = None
    rental_rate: float | None = Field(default=None, gt=0, le=1_000_000)
    transmission: Transmission | None = None
    seating_capacity: int | None = Field(default=None, gt=0, le=60)
    fuel_type: str | None = None
    last_service_date: date | None = None
    next_service_due: date | None = None


class RateIn(BaseModel):
    rental_rate: float = Field(gt=0, le=1_000_000)


class CustomerIn(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    email: EmailStr
    phone: str = Field(min_length=7, max_length=20)
    driver_license: str = Field(min_length=5, max_length=30)
    address: str = Field(min_length=3, max_length=300)


class CustomerUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=100)
    email: EmailStr | None = None
    phone: str | None = Field(default=None, min_length=7, max_length=20)
    driver_license: str | None = Field(default=None, min_length=5, max_length=30)
    address: str | None = Field(default=None, min_length=3, max_length=300)


class RentalCreate(BaseModel):
    customer_id: int
    vehicle_id: int
    rental_date: date
    return_date: date

    @model_validator(mode="after")
    def check_dates(self):
        if self.return_date < self.rental_date:
            raise ValueError("return_date must be on or after rental_date")
        return self


class ReturnIn(BaseModel):
    actual_return_date: date | None = None
    damage_reported: bool = False
    damage_notes: str | None = Field(default=None, max_length=500)


class PaymentIn(BaseModel):
    rental_id: int
    amount: float = Field(gt=0)
    payment_method: Literal["Cash", "Card", "UPI"]
    payment_date: date | None = None


class MaintenanceIn(BaseModel):
    vehicle_id: int
    service_date: date
    description: str = Field(min_length=3, max_length=300)
    cost: float = Field(ge=0, default=0)
    status: Literal["scheduled", "in_progress", "completed"] = "completed"
    issue_type: Literal["service", "repair", "damage"] = "service"


class MaintenanceUpdate(BaseModel):
    service_date: date | None = None
    description: str | None = Field(default=None, min_length=3, max_length=300)
    cost: float | None = Field(default=None, ge=0)
    status: Literal["scheduled", "in_progress", "completed"] | None = None
    issue_type: Literal["service", "repair", "damage"] | None = None
