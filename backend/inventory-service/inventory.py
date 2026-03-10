from fastapi import APIRouter, HTTPException, Depends, Query
from typing import List
import logging
from models import (
    InventoryRequest,
    InventoryResponse,
    UpdateQuantityRequest,
    ReserveRequest,
    ReserveResponse,
    BulkInventoryResponse,
)
from redis_client import get_redis_client

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/inventory", tags=["inventory"])

INVENTORY_KEY_PREFIX = "inventory:"

async def get_inventory_count(redis_client, key: str) -> int:
    """Get inventory count safely"""
    count = await redis_client.get(key)
    return int(count) if count else 0

@router.get("/batch", response_model=BulkInventoryResponse)
async def get_bulk_inventory(
    book_ids: List[int] = Query(..., description="List of book IDs"),
    redis_client=Depends(get_redis_client)
):
    """Get inventory for multiple books in one request"""
    if not book_ids or len(book_ids) > 100:
        raise HTTPException(status_code=400, detail="Provide 1-100 book IDs")
    
    inventories = []
    total = 0
    
    for book_id in book_ids:
        key = f"{INVENTORY_KEY_PREFIX}{book_id}"
        count = await get_inventory_count(redis_client, key)
        
        if count > 0 or await redis_client.exists(key):
            inventories.append(InventoryResponse(
                book_id=book_id,
                count=count,
                available=count > 0
            ))
            total += count
    
    return BulkInventoryResponse(inventories=inventories, total_count=total)

@router.get("/{book_id}", response_model=InventoryResponse)
async def get_inventory(
    book_id: int,
    redis_client=Depends(get_redis_client)
):
    """Get current inventory for a book"""
    key = f"{INVENTORY_KEY_PREFIX}{book_id}"
    count = await get_inventory_count(redis_client, key)
    
    if count == 0 and not await redis_client.exists(key):
        raise HTTPException(status_code=404, detail=f"Inventory for book {book_id} not found")
    
    return InventoryResponse(
        book_id=book_id,
        count=count,
        available=count > 0
    )

@router.post("/{book_id}", response_model=InventoryResponse, status_code=201)
async def initialize_inventory(
    book_id: int,
    request: InventoryRequest,
    redis_client=Depends(get_redis_client)
):
    """Initialize inventory for a new book"""
    key = f"{INVENTORY_KEY_PREFIX}{book_id}"
    
    if await redis_client.exists(key):
        raise HTTPException(status_code=409, detail=f"Inventory already exists for book {book_id}")
    
    await redis_client.set(key, request.initial_count)
    logger.info(f"Initialized inventory for book {book_id} with count {request.initial_count}")
    
    return InventoryResponse(
        book_id=book_id,
        count=request.initial_count,
        available=request.initial_count > 0
    )

@router.put("/{book_id}", response_model=InventoryResponse)
async def update_inventory(
    book_id: int,
    request: UpdateQuantityRequest,
    redis_client=Depends(get_redis_client)
):
    """Update inventory by adding or subtracting quantity"""
    key = f"{INVENTORY_KEY_PREFIX}{book_id}"
    update_script = """
    local current = redis.call('get', KEYS[1])
    if current == false then
        return current
    end
    current = tonumber(current)
    local new_count = current + tonumber(ARGV[1])
    if new_count < 0 then
        new_count = 0
    end
    redis.call('set', KEYS[1], new_count)
    return new_count
    """
    
    result = await redis_client.eval(update_script, 1, key, request.quantity)
    
    if result is None:
        raise HTTPException(status_code=404, detail=f"Inventory for book {book_id} not found")
        
    new_count = int(result)
    logger.info(f"Updated inventory for book {book_id}. New count: {new_count}")
    
    return InventoryResponse(
        book_id=book_id,
        count=new_count,
        available=new_count > 0
    )

@router.post("/{book_id}/reserve", response_model=ReserveResponse)
async def reserve_copies(
    book_id: int,
    request: ReserveRequest,
    redis_client=Depends(get_redis_client)
):
    """Reserve/borrow copies (atomic operation with Lua)"""
    key = f"{INVENTORY_KEY_PREFIX}{book_id}"
    reserve_script = """
    local current = redis.call('get', KEYS[1])
    if current == false then
        return -1
    end
    current = tonumber(current)
    local requested = tonumber(ARGV[1])
    if current < requested then
        return -2
    end
    local new_count = current - requested
    redis.call('set', KEYS[1], new_count)
    return new_count
    """
    
    result = await redis_client.eval(reserve_script, 1, key, request.quantity)
    
    if result == -1:
        raise HTTPException(status_code=404, detail=f"Inventory for book {book_id} not found")
    elif result == -2:
        current_count = await get_inventory_count(redis_client, key)
        raise HTTPException(
            status_code=400,
            detail=f"Insufficient stock. Available: {current_count}, Requested: {request.quantity}"
        )
        
    new_count = int(result)
    logger.info(f"Reserved {request.quantity} copies of book {book_id}. Remaining: {new_count}")
    
    return ReserveResponse(
        book_id=book_id,
        reserved_quantity=request.quantity,
        remaining_count=new_count
    )

@router.delete("/{book_id}", status_code=204)
async def delete_inventory(
    book_id: int,
    redis_client=Depends(get_redis_client)
):
    """Remove inventory entry"""
    key = f"{INVENTORY_KEY_PREFIX}{book_id}"
    
    if not await redis_client.exists(key):
        raise HTTPException(status_code=404, detail=f"Inventory for book {book_id} not found")
    
    await redis_client.delete(key)
    logger.info(f"Deleted inventory for book {book_id}")
    
    return None