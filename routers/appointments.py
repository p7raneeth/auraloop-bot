from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from schemas.appointment import AppointmentListResponse, AppointmentResponse
from services.auth_service import get_current_user
from services.appointment_service import get_user_appointments
from models.user import User

router = APIRouter(prefix="/appointments", tags=["Appointments"])


@router.get("/", response_model=AppointmentListResponse)
async def list_appointments(
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get the current user's appointment history."""
    appointments, total = await get_user_appointments(
        current_user.id, db, skip=skip, limit=limit
    )
    return AppointmentListResponse(
        appointments=[AppointmentResponse(**appt) for appt in appointments],
        total=total,
    )
