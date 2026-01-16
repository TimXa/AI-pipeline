import os
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    # Если в .env пусто, подставит дефолт (для локалки)
    DATABASE_URL: str = "postgresql://postgres:postgres@db:5432/n8n_task"
    OPENROUTER_API_KEY: str = ""
    PERPLEXITY_API_KEY: str = "" # Для реальных запросов
    
    # Настройки ретраев
    MAX_RETRIES: int = 3
    
    class Config:
        env_file = ".env"

settings = Settings()