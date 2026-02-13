import uuid
from typing import Optional
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from models.notification import Notification, NotificationType, RecipientType
from models.appointment import Appointment
from models.user import User
from models.salon import Stylist, SubService, Branch
async def create_booking_notifications(
    appointment_id: uuid.UUID,
    db: AsyncSession,
) -> list[Notification]:
    """Create notifications for user, owner, and stylist when a booking is confirmed."""

    # Fetch appointment with related data
    result = await db.execute(
        select(Appointment).where(Appointment.id == appointment_id)
    )
    appointment = result.scalar_one_or_none()
    if not appointment:
        return []

    # Fetch related entities
    user_result = await db.execute(select(User).where(User.id == appointment.user_id))
    user = user_result.scalar_one()

    stylist_result = await db.execute(
        select(Stylist).where(Stylist.id == appointment.stylist_id)
    )
    stylist = stylist_result.scalar_one()

    sub_service_result = await db.execute(
        select(SubService).where(SubService.id == appointment.sub_service_id)
    )
    sub_service = sub_service_result.scalar_one()

    branch_result = await db.execute(
        select(Branch).where(Branch.id == appointment.branch_id)
    )
    branch = branch_result.scalar_one()

    user_name = user.name or user.phone
    notifications = []

    # 1. Notification for the user
    user_notification = Notification(
        user_id=user.id,
        appointment_id=appointment.id,
        recipient_type=RecipientType.USER,
        recipient_identifier=user.phone,
        notification_type=NotificationType.BOOKING_CREATED,
        title="Booking Confirmed!",
        message=(
            f"Hi {user_name}! Your appointment for {sub_service.name} "
            f"with {stylist.name} at {branch.name} is booked for "
            f"{appointment.preferred_date} at {appointment.preferred_time}. "
            f"Duration: {appointment.duration_minutes} mins | Price: ₹{appointment.price}"
        ),
    )
    notifications.append(user_notification)

    # 2. Notification for the salon owner
    owner_notification = Notification(
        user_id=None,
        appointment_id=appointment.id,
        recipient_type=RecipientType.OWNER,
        recipient_identifier="salon_owner",
        notification_type=NotificationType.BOOKING_CREATED,
        title="New Booking Received",
        message=(
            f"New appointment: {user_name} ({user.phone}) booked {sub_service.name} "
            f"with {stylist.name} at {branch.name} on "
            f"{appointment.preferred_date} at {appointment.preferred_time}."
        ),
    )
    notifications.append(owner_notification)

    # 3. Notification for the stylist
    stylist_notification = Notification(
        user_id=None,
        appointment_id=appointment.id,
        recipient_type=RecipientType.STYLIST,
        recipient_identifier=stylist.phone or stylist.name,
        notification_type=NotificationType.BOOKING_CREATED,
        title="New Appointment Assigned",
        message=(
            f"Hi {stylist.name}! You have a new appointment: "
            f"{sub_service.name} for {user_name} on "
            f"{appointment.preferred_date} at {appointment.preferred_time} "
            f"at {branch.name}. Duration: {appointment.duration_minutes} mins."
        ),
    )
    notifications.append(stylist_notification)

    db.add_all(notifications)
    await db.commit()

    return notifications
async def get_user_notifications(
    user_id: uuid.UUID, db: AsyncSession, skip: int = 0, limit: int = 20
) -> tuple[list[Notification], int]:
    """Get notifications for a user."""
    count_result = await db.execute(
        select(func.count()).where(Notification.user_id == user_id)
    )
    total = count_result.scalar()

    result = await db.execute(
        select(Notification)
        .where(Notification.user_id == user_id)
        .order_by(Notification.created_at.desc())
        .offset(skip)
        .limit(limit)
    )
    notifications = result.scalars().all()

    return notifications, total
async def mark_notification_read(
    notification_id: uuid.UUID, user_id: uuid.UUID, db: AsyncSession
) -> Optional[Notification]:
    """Mark a notification as read."""
    result = await db.execute(
        select(Notification).where(
            Notification.id == notification_id, Notification.user_id == user_id
        )
    )
    notification = result.scalar_one_or_none()
    if notification:
        notification.is_read = True
        await db.commit()
    return notification