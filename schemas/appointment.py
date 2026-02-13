from pydantic import BaseModel
from typing import Optional
from uuid import UUID
from datetime import datetime

class AppointmentResponse(BaseModel):
    id: UUID
    user_id: UUID
    branch_name: str
    stylist_name: str
    service_name: str
    sub_service_name: str
    preferred_date: str
    preferred_time: str
    price: float
    duration_minutes: int
    status: str
    notes: Optional[str]
    created_at: datetime

    model_config = {"from_attributes": True}
class AppointmentListResponse(BaseModel):
    appointments: list[AppointmentResponse]
    total: int