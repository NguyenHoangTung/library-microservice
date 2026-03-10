from fastapi import FastAPI
import logging
from inventory import router as inventory_router
from redis_client import init_redis, close_redis, redis_health_check
from models import HealthCheckResponse
from kafka_consumer import start_kafka_consumer, stop_kafka_consumer

from logger_setup import setup_logging
from correlation_middleware import CorrelationIdMiddleware
setup_logging("Inventory Service")
logger = logging.getLogger(__name__)

app = FastAPI(
    title="Inventory Service",
    version="1.0.0",
    description="Manages book inventory using Redis"
)
app.add_middleware(CorrelationIdMiddleware)
app.include_router(inventory_router)

@app.on_event("startup")
async def startup():
    """Initialize resources on startup"""
    logger.info("Starting Inventory Service...")
    await init_redis()
    await start_kafka_consumer()
    logger.info("Inventory Service started successfully")

@app.on_event("shutdown")
async def shutdown():
    """Cleanup resources on shutdown"""
    logger.info("Shutting down Inventory Service...")
    await stop_kafka_consumer()
    await close_redis()
    logger.info("Inventory Service shutdown complete")

@app.get("/health", response_model=HealthCheckResponse)
async def health_check():
    """Health check endpoint with Redis connectivity"""
    redis_connected = await redis_health_check()
    
    return HealthCheckResponse(
        status="healthy",
        redis_connected=redis_connected,
        service="inventory-service"
    )

@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "service": "inventory-service",
        "version": "1.0.0",
        "docs": "/docs"
    }