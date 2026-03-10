from fastapi import FastAPI
from book import router as book_router
from database import init_db
from kafka_producer import init_kafka_producer, close_kafka_producer
from logger_setup import setup_logging
from correlation_middleware import CorrelationIdMiddleware
setup_logging("Book Service")

app = FastAPI(title="Book Service", version="1.0.0")
app.add_middleware(CorrelationIdMiddleware)
app.include_router(book_router)

@app.on_event("startup")
async def startup():
    """Initialize database tables on startup"""
    await init_db()
    await init_kafka_producer()

@app.on_event("shutdown")
async def shutdown():
    """Cleanup on shutdown"""
    await close_kafka_producer()

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "service": "book-service"}

