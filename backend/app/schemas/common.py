from typing import Literal

from pydantic import BaseModel, ConfigDict

VehicleType = Literal["Hatchback", "Sedan", "SUV", "MUV", "Bike", "Scooter", "Luxury"]
Transmission = Literal["Manual", "Automatic"]
FuelType = Literal["Petrol", "Diesel", "CNG", "Electric", "Hybrid"]
VehicleStatus = Literal["Available", "Rented", "Under Maintenance"]
RentalStatus = Literal["reserved", "ongoing", "completed", "cancelled"]
PaymentMethod = Literal["Cash", "Card", "UPI"]
PaymentStatus = Literal["paid", "pending", "refunded"]
MaintenanceStatus = Literal["scheduled", "in_progress", "completed"]
IssueType = Literal["service", "repair", "damage"]

VEHICLE_TYPES: tuple[str, ...] = VehicleType.__args__  # type: ignore[attr-defined]


class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class Message(BaseModel):
    message: str
