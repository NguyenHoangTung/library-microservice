from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    DATABASE_URL: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/bookdb"
    KAFKA_BROKER_URL: str = "kafka:29092"
    
    class Config:
        env_file = ".env"

settings = Settings()
