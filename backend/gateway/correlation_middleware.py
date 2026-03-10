import uuid
from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware
from logger_setup import correlation_id_ctx
import logging

logger = logging.getLogger(__name__)

class CorrelationIdMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        correlation_id = request.headers.get("X-Correlation-ID")
        if not correlation_id:
            correlation_id = str(uuid.uuid4())
        token = correlation_id_ctx.set(correlation_id)
        
        logger.info(f"Incoming Request: {request.method} {request.url.path}")
        response = await call_next(request)
        response.headers["X-Correlation-ID"] = correlation_id
        
        logger.info(f"Outgoing Response: {response.status_code}")
        correlation_id_ctx.reset(token)
        
        return response
