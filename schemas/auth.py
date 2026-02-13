from pydantic import BaseModel, Field
from typing import Optional
from uuid import UUID
class RequestOTP(BaseModel):
    phone: str = Field(..., min_length=10, max_length=20, examples=["+919876543210"])

class VerifyOTP(BaseModel):
    phone: str = Field(..., min_length=10, max_length=20)
    code: str = Field(..., min_length=4, max_length=10)

class UpdateProfile(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user_id: UUID
    is_new_user: bool
    
class UserResponse(BaseModel):
    id: UUID
    phone: str
    name: Optional[str]
    is_active: bool

    model_config = {"from_attributes": True}
class OTPResponse(BaseModel):
    message: str
    otp_code: Optional[str] = None  # Only returned in DEBUG mode