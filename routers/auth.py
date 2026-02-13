from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from config import get_settings
from schemas.auth import (
    RequestOTP,
    VerifyOTP,
    UpdateProfile,
    TokenResponse,
    UserResponse,
    OTPResponse,
)
from services.auth_service import request_otp, verify_otp, get_current_user
from models.user import User

router = APIRouter(prefix="/auth", tags=["Authentication"])
settings = get_settings()


@router.post("/request-otp", response_model=OTPResponse)
async def request_otp_endpoint(payload: RequestOTP, db: AsyncSession = Depends(get_db)):
    """Request an OTP for phone-based authentication."""
    code, message = await request_otp(payload.phone, db)

    response = {"message": message}
    # In debug mode, return the OTP code (for development/testing)
    if settings.DEBUG:
        response["otp_code"] = code

    return response


@router.post("/verify-otp", response_model=TokenResponse)
async def verify_otp_endpoint(payload: VerifyOTP, db: AsyncSession = Depends(get_db)):
    """Verify OTP and receive an access token."""
    user, token, is_new_user = await verify_otp(payload.phone, payload.code, db)
    return TokenResponse(
        access_token=token,
        user_id=user.id,
        is_new_user=is_new_user,
    )


@router.get("/me", response_model=UserResponse)
async def get_profile(current_user: User = Depends(get_current_user)):
    """Get the current user's profile."""
    return current_user


@router.patch("/me", response_model=UserResponse)
async def update_profile(
    payload: UpdateProfile,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Update the current user's name."""
    current_user.name = payload.name
    await db.commit()
    await db.refresh(current_user)
    return current_user
