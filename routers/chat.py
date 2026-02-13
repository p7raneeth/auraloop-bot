from uuid import UUID
from typing import Optional

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from schemas.chat import ChatMessageRequest, ChatResponse, ChatSessionResponse, ChatMessageResponse
from services.auth_service import get_current_user
from services.chat_service import process_chat_message, get_chat_history, start_new_session
from models.user import User

router = APIRouter(prefix="/chat", tags=["Chatbot"])
@router.post("/message", response_model=ChatResponse)
async def send_message(
    payload: ChatMessageRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Send a message to the booking chatbot and receive a response."""
    session_id, assistant_reply, booking_state = await process_chat_message(
        user=current_user,
        user_message=payload.message,
        db=db,
    )
    return ChatResponse(
        session_id=session_id,
        assistant_message=assistant_reply,
        booking_state=booking_state,
    )
@router.get("/history", response_model=ChatSessionResponse)
async def get_history(
    session_id: Optional[UUID] = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get the chat history for the current or specified session."""
    sid, messages = await get_chat_history(current_user.id, session_id, db)
    return ChatSessionResponse(
        session_id=sid or current_user.id,  # fallback if no session
        messages=[
            ChatMessageResponse(
                role=m.role,
                content=m.content,
                created_at=m.created_at,
            )
            for m in messages
        ],
    )
@router.post("/new-session")
async def new_session(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Start a new chat session (deactivates previous ones)."""
    session = await start_new_session(current_user.id, db)
    return {"session_id": session.id, "message": "New booking session started!"}