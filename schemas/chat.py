from pydantic import BaseModel, Field
from typing import Optional
from uuid import UUID
from datetime import datetime
class ChatMessageRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=2000)
class ChatMessageResponse(BaseModel):
    role: str
    content: str
    created_at: datetime

    model_config = {"from_attributes": True}
class ChatSessionResponse(BaseModel):
    session_id: UUID
    messages: list[ChatMessageResponse]

    model_config = {"from_attributes": True}
class ChatResponse(BaseModel):
    session_id: UUID
    assistant_message: str
    booking_state: Optional[dict] = None