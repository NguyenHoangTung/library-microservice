from fastapi import FastAPI, HTTPException, Depends
from pydantic import BaseModel
from auth import verify_jwt_token
import httpx
import logging
from typing import Optional
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

from logger_setup import setup_logging, correlation_id_ctx
from correlation_middleware import CorrelationIdMiddleware
setup_logging("API Gateway")
logger = logging.getLogger(__name__)

app = FastAPI(title="API Gateway", version="1.0.0")
app.add_middleware(CorrelationIdMiddleware)

from config import settings
BOOK_SERVICE_URL = settings.BOOK_SERVICE_URL
INVENTORY_SERVICE_URL = settings.INVENTORY_SERVICE_URL
class ProductDetails(BaseModel):
    isbn: str
    title: Optional[str] = None
    author: Optional[str] = None
    stock: int = 0
    available: bool = False
    book_id: Optional[int] = None
    
    class Config:
        from_attributes = True

@app.get("/health")
async def health_check():
    """Health check endpoint for the gateway"""
    return {"status": "healthy", "service": "api-gateway"}

@app.get("/product-details/{isbn}", response_model=ProductDetails)
async def get_product_details(isbn: str, token_payload: dict = Depends(verify_jwt_token)):
    """
    Get combined product details from Book Service and Inventory Service.
    Requires a valid JWT token.
    
    Calls:
    - Book Service to get title and author
    - Inventory Service to get stock/availability
    
    Returns combined data as a single JSON response.
    """
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=10),
        retry=retry_if_exception_type((httpx.ConnectError, httpx.TimeoutException)),
        reraise=True
    )
    async def fetch_data(client, url, headers):
        return await client.get(url, headers=headers, follow_redirects=True)

    try:
        trace_id = correlation_id_ctx.get()
        headers = {"X-Correlation-ID": trace_id}
        
        async with httpx.AsyncClient(timeout=10.0) as client:
            book_response = await fetch_data(client, f"{BOOK_SERVICE_URL}/books/{isbn}", headers)
            inventory_response = await fetch_data(client, f"{INVENTORY_SERVICE_URL}/inventory/{isbn}", headers)
        if book_response.status_code == 404:
            logger.warning(f"Book not found for ISBN: {isbn}")
            raise HTTPException(status_code=404, detail=f"Product with ISBN {isbn} not found")
        
        if book_response.status_code != 200:
            logger.error(f"Book Service error: {book_response.status_code}")
            raise HTTPException(
                status_code=502,
                detail="Error retrieving book information from Book Service"
            )
        
        book_data = book_response.json()
        stock_info = {
            "stock": 0,
            "available": False
        }
        
        if inventory_response.status_code == 200:
            inventory_data = inventory_response.json()
            stock_info["stock"] = inventory_data.get("count", 0)
            stock_info["available"] = inventory_data.get("available", False)
        elif inventory_response.status_code != 404:
            logger.warning(f"Inventory Service returned {inventory_response.status_code}")
        product_details = ProductDetails(
            isbn=isbn,
            title=book_data.get("title"),
            author=book_data.get("author"),
            stock=stock_info["stock"],
            available=stock_info["available"],
            book_id=book_data.get("id")
        )
        
        logger.info(f"Successfully retrieved product details for ISBN: {isbn}")
        return product_details
        
    except httpx.ConnectError as e:
        logger.error(f"Connection error while calling microservices: {str(e)}")
        raise HTTPException(
            status_code=503,
            detail="Unable to reach one or more microservices"
        )
    except httpx.TimeoutException as e:
        logger.error(f"Timeout while calling microservices: {str(e)}")
        raise HTTPException(
            status_code=504,
            detail="Microservice request timeout"
        )
    except Exception as e:
        logger.error(f"Unexpected error in get_product_details: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail="Internal server error"
        )
