from pydantic_settings import BaseSettings
from typing import Optional

class Settings(BaseSettings):
    # API Keys
    RAPIDAPI_KEY: Optional[str] = None
    SPOONACULAR_API_KEY: Optional[str] = None
    GOOGLE_SPEECH_API_KEY: Optional[str] = None  # Can be ignored or removed if voice unused

    # Database URL
    DATABASE_URL: str = "sqlite:///./food_orders.db"
    BACKEND_URL: Optional[str] = None

    # Redis URL
    REDIS_URL: str = "redis://localhost:6379"

    # App configuration
    API_V1_STR: str = "/api/v1"
    PROJECT_NAME: str = "AI Food Ordering Agent"
    DEBUG: bool = True

    # Voice-related config (not used if voice removed)
    SPEECH_TIMEOUT: int = 5
    MAX_AUDIO_FILE_SIZE: int = 10 * 1024 * 1024  # 10MB

    class Config:
        env_file = ".env"

settings = Settings()
