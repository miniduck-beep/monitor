from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    # Application
    APP_NAME: str = "Uptime Nexus"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False
    
    # Database
    DATABASE_URL: str = "postgresql+asyncpg://postgres:postgres@db:5432/uptime_nexus"
    
    # Redis
    REDIS_URL: str = "redis://redis:6379/0"
    
    # Security
    SECRET_KEY: str = "CHANGE-THIS-SECRET-KEY-IN-PRODUCTION-MINIMUM-32-CHARACTERS-REQUIRED"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    
    # Email configuration
    SMTP_HOST: Optional[str] = None
    SMTP_PORT: Optional[int] = 587  # Default 587 for STARTTLS, use 465 for SSL
    SMTP_USER: Optional[str] = None
    SMTP_PASSWORD: Optional[str] = None
    SMTP_FROM: Optional[str] = None
    
    # Uptime Kuma
    UPTIME_KUMA_URL: str = "http://uptime-kuma:3001"
    UPTIME_KUMA_USERNAME: Optional[str] = None
    UPTIME_KUMA_PASSWORD: Optional[str] = None
    
    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()
