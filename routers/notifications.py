from uuid import UUID

from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from schemas.notification import NotificationListResponse, NotificationResponse
from services.auth_service import get_current_user
from services.notification_service import get_user_notifications, mark_notification_read
from models.user import User

router = APIRouter(prefix="/notifications", tags=["Notifications"])


@router.get("/", response_model=NotificationListResponse)
async def list_notifications(
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get the current user's notifications."""
    notifications, total = await get_user_notifications(
        current_user.id, db, skip=skip, limit=limit
    )
    return NotificationListResponse(
        notifications=[
            NotificationResponse(
                id=n.id,
                recipient_type=n.recipient_type.value,
                notification_type=n.notification_type.value,
                title=n.title,
                message=n.message,
                is_read=n.is_read,
                created_at=n.created_at,
            )
            for n in notifications
        ],
        total=total,
    )


@router.patch("/{notification_id}/read")
async def mark_as_read(
    notification_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Mark a notification as read."""
    notification = await mark_notification_read(notification_id, current_user.id, db)
    if not notification:
        raise HTTPException(status_code=404, detail="Notification not found")
    return {"message": "Notification marked as read"}
