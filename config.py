from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    # Database
    DATABASE_URL: str = "postgresql+asyncpg://postgres:postgres123@localhost:5432/salon_booking"


    # JWT
    JWT_SECRET_KEY: str = "your-super-secret-key-change-in-production"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440  # 24 hours

    # OTP
    OTP_EXPIRY_SECONDS: int = 300  # 5 minutes
    OTP_LENGTH: int = 6

    # Anthropic
    ANTHROPIC_API_KEY: str = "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"
    # App
    APP_NAME: str = "Salon Booking API"
    DEBUG: bool = True

    model_config = {"env_file": ".env", "extra": "ignore"}


@lru_cache
def get_settings() -> Settings:
    return Settings()
