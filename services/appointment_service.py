import uuid

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from models.appointment import Appointment
from models.salon import Branch, Stylist, SubService, Service


async def get_user_appointments(
    user_id: uuid.UUID, db: AsyncSession, skip: int = 0, limit: int = 20
) -> tuple[list[dict], int]:
    """Fetch user appointments with related data."""
    count_result = await db.execute(
        select(func.count()).select_from(Appointment).where(Appointment.user_id == user_id)
    )
    total = count_result.scalar()

    result = await db.execute(
        select(Appointment)
        .where(Appointment.user_id == user_id)
        .order_by(Appointment.created_at.desc())
        .offset(skip)
        .limit(limit)
    )
    appointments = result.scalars().all()

    # Enrich with related data
    enriched = []
    for appt in appointments:
        branch = (
            await db.execute(select(Branch).where(Branch.id == appt.branch_id))
        ).scalar_one()
        stylist = (
            await db.execute(select(Stylist).where(Stylist.id == appt.stylist_id))
        ).scalar_one()
        sub_service = (
            await db.execute(
                select(SubService).where(SubService.id == appt.sub_service_id)
            )
        ).scalar_one()
        service = (
            await db.execute(
                select(Service).where(Service.id == sub_service.service_id)
            )
        ).scalar_one()

        enriched.append(
            {
                "id": appt.id,
                "user_id": appt.user_id,
                "branch_name": branch.name,
                "stylist_name": stylist.name,
                "service_name": service.name,
                "sub_service_name": sub_service.name,
                "preferred_date": appt.preferred_date,
                "preferred_time": appt.preferred_time,
                "price": float(appt.price),
                "duration_minutes": appt.duration_minutes,
                "status": appt.status.value,
                "notes": appt.notes,
                "created_at": appt.created_at,
            }
        )

    return enriched, total
