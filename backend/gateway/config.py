from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    BOOK_SERVICE_URL: str = "http://book-service:8000"
    INVENTORY_SERVICE_URL: str = "http://inventory-service:8002"
    
    JWT_SECRET_KEY: str = "09d25e094faa6ca2556c818166b7a9563b93f7099f6f0f4caa6cf63b88e8d3e7"
    JWT_ALGORITHM: str = "HS256"
    
    class Config:
        env_file = ".env"

settings = Settings()
