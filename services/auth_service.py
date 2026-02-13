import random
import string
import uuid
from datetime import datetime, timedelta, timezone

import jwt
from jwt.exceptions import PyJWTError
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from config import get_settings
from database import get_db
from models.user import User, OTP

settings = get_settings()
security = HTTPBearer()


def generate_otp(length: int = 6) -> str:
    return "".join(random.choices(string.digits, k=length))


def create_access_token(user_id: uuid.UUID) -> str:
    expire = datetime.now(timezone.utc) + timedelta(
        minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES
    )
    payload = {"sub": str(user_id), "exp": expire}
    return jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


async def request_otp(phone: str, db: AsyncSession) -> tuple[str, str]:
    """Generate and store an OTP for the given phone number."""
    code = generate_otp(settings.OTP_LENGTH)
    expires_at = datetime.now(timezone.utc) + timedelta(seconds=settings.OTP_EXPIRY_SECONDS)

    otp = OTP(phone=phone, code=code, expires_at=expires_at)
    db.add(otp)
    await db.commit()

    # In production, send SMS here
    return code, f"OTP sent to {phone}"


async def verify_otp(phone: str, code: str, db: AsyncSession) -> tuple[User, str, bool]:
    """Verify OTP and return user + access token. Creates user if new."""
    result = await db.execute(
        select(OTP)
        .where(OTP.phone == phone, OTP.code == code, OTP.is_used == False)
        .order_by(OTP.created_at.desc())
        .limit(1)
    )
    otp = result.scalar_one_or_none()

    if not otp:
        raise HTTPException(status_code=400, detail="Invalid OTP")

    if otp.expires_at < datetime.now(timezone.utc):
        raise HTTPException(status_code=400, detail="OTP has expired")

    # Mark OTP as used
    otp.is_used = True

    # Find or create user
    result = await db.execute(select(User).where(User.phone == phone))
    user = result.scalar_one_or_none()
    is_new_user = False

    if not user:
        user = User(phone=phone)
        db.add(user)
        is_new_user = True

    await db.commit()
    await db.refresh(user)

    token = create_access_token(user.id)
    return user, token, is_new_user


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: AsyncSession = Depends(get_db),
) -> User:
    """Dependency to extract and validate current user from JWT token."""
    token = credentials.credentials
    try:
        payload = jwt.decode(
            token, settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM]
        )
        user_id = payload.get("sub")
        if user_id is None:
            raise HTTPException(status_code=401, detail="Invalid token")
    except PyJWTError:
        raise HTTPException(status_code=401, detail="Invalid token")

    result = await db.execute(select(User).where(User.id == uuid.UUID(user_id)))
    user = result.scalar_one_or_none()

    if not user or not user.is_active:
        raise HTTPException(status_code=401, detail="User not found or inactive")

    return user