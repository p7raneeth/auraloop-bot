from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from config import get_settings
from database import init_db
from routers import auth, chat, appointments, notifications

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize database tables on startup."""
    await init_db()
    yield


app = FastAPI(
    title=settings.APP_NAME,
    description=(
        "API for a salon appointment booking application powered by an AI chatbot. "
        "Users authenticate via phone OTP, then interact with a conversational assistant "
        "that guides them through selecting services, branches, stylists, and scheduling."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

# CORS — allow all origins in development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register routers
app.include_router(auth.router, prefix="/api/v1")
app.include_router(chat.router, prefix="/api/v1")
app.include_router(appointments.router, prefix="/api/v1")
app.include_router(notifications.router, prefix="/api/v1")


@app.get("/", tags=["Health"])
async def root():
    return {
        "app": settings.APP_NAME,
        "status": "running",
        "docs": "/docs",
    }


@app.get("/health", tags=["Health"])
async def health_check():
    return {"status": "healthy"}

# # ── TEMPORARY: Bypass auth for testing ──
# from services.auth_service import get_current_user
# from models.user import User
# import uuid

# async def fake_user():
#     return User(
#         id=uuid.UUID("00000000-0000-0000-0000-000000000001"),
#         phone="+919999999999",
#         name="Test User",
#         is_active=True,
#     )

# app.dependency_overrides[get_current_user] = fake_user
# # ── END TEMPORARY ──