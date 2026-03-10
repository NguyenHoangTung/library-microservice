from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    REDIS_HOST: str = "redis"
    REDIS_PORT: int = 6379
    REDIS_DB: int = 0
    KAFKA_BROKER_URL: str = "kafka:29092"
    
    class Config:
        env_file = ".env"

settings = Settings()
