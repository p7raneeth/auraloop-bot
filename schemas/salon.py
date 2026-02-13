from pydantic import BaseModel
from typing import Optional
from uuid import UUID
class ServiceResponse(BaseModel):
    id: UUID
    name: str
    description: Optional[str]

    model_config = {"from_attributes": True}
class SubServiceResponse(BaseModel):
    id: UUID
    service_id: UUID
    name: str
    description: Optional[str]
    duration_minutes: int
    price: float

    model_config = {"from_attributes": True}
class BranchResponse(BaseModel):
    id: UUID
    name: str
    address: str
    city: str
    phone: Optional[str]
    opening_time: str
    closing_time: str

    model_config = {"from_attributes": True}
class StylistResponse(BaseModel):
    id: UUID
    branch_id: UUID
    name: str
    phone: Optional[str]
    specialization: Optional[str]
    experience_years: Optional[int]

    model_config = {"from_attributes": True}