import uuid
from typing import Optional
from typing import Any
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from models.chat import ChatSession, ChatMessage
from models.user import User
from chatbot.engine import ChatbotEngine

async def get_or_create_session(
    user_id: uuid.UUID, db: AsyncSession
) -> ChatSession:
    """Get the user's active chat session, or create a new one."""
    result = await db.execute(
        select(ChatSession)
        .where(ChatSession.user_id == user_id, ChatSession.is_active == True)
        .options(selectinload(ChatSession.messages))
        .order_by(ChatSession.created_at.desc())
        .limit(1)
    )
    session = result.scalar_one_or_none()

    if not session:
        session = ChatSession(user_id=user_id, booking_state={})
        db.add(session)
        await db.commit()
        await db.refresh(session)
        # Eagerly load messages (will be empty for new session)
        result = await db.execute(
            select(ChatSession)
            .where(ChatSession.id == session.id)
            .options(selectinload(ChatSession.messages))
        )
        session = result.scalar_one()

    return session
async def build_conversation_history(session: ChatSession) -> list[dict[str, Any]]:
    """Build the conversation history from stored messages for the LLM."""
    messages = []
    for msg in session.messages:
        messages.append({"role": msg.role, "content": msg.content})
    return messages
async def process_chat_message(
    user: User,
    user_message: str,
    db: AsyncSession,
) -> tuple[uuid.UUID, str, Optional[dict]]:
    """
    Process a chat message: store it, run through the chatbot, store the response.
    Returns (session_id, assistant_reply, booking_state).
    """
    session = await get_or_create_session(user.id, db)

    # Store user message
    user_msg = ChatMessage(
        session_id=session.id,
        role="user",
        content=user_message,
    )
    db.add(user_msg)
    await db.commit()

    # Build conversation history for LLM (excluding the just-added message,
    # since we'll pass it separately)
    history = await build_conversation_history(session)
    # Remove the last message since we pass it separately to the engine
    if history and history[-1]["role"] == "user":
        history = history[:-1]

    # Process through chatbot engine
    engine = ChatbotEngine(db=db, user=user)
    assistant_reply = await engine.process_message(history, user_message)

    # Store assistant response
    assistant_msg = ChatMessage(
        session_id=session.id,
        role="assistant",
        content=assistant_reply,
    )
    db.add(assistant_msg)
    await db.commit()

    return session.id, assistant_reply, session.booking_state
async def get_chat_history(
    user_id: uuid.UUID, session_id: Optional[uuid.UUID], db: AsyncSession
) -> tuple[Optional[uuid.UUID], list[ChatMessage]]:
    """Get chat history for a user's session."""
    if session_id:
        result = await db.execute(
            select(ChatSession)
            .where(ChatSession.id == session_id, ChatSession.user_id == user_id)
            .options(selectinload(ChatSession.messages))
        )
    else:
        result = await db.execute(
            select(ChatSession)
            .where(ChatSession.user_id == user_id, ChatSession.is_active == True)
            .options(selectinload(ChatSession.messages))
            .order_by(ChatSession.created_at.desc())
            .limit(1)
        )

    session = result.scalar_one_or_none()
    if not session:
        return None, []

    return session.id, session.messages
async def start_new_session(user_id: uuid.UUID, db: AsyncSession) -> ChatSession:
    """Deactivate old sessions and start a fresh one."""
    # Deactivate all active sessions
    result = await db.execute(
        select(ChatSession).where(
            ChatSession.user_id == user_id, ChatSession.is_active == True
        )
    )
    active_sessions = result.scalars().all()
    for s in active_sessions:
        s.is_active = False

    # Create new session
    new_session = ChatSession(user_id=user_id, booking_state={})
    db.add(new_session)
    await db.commit()
    await db.refresh(new_session)
    return new_session