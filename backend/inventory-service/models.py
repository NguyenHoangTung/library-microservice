from pydantic import BaseModel, Field
from typing import List

class InventoryRequest(BaseModel):
    """Request model for inventory initialization"""
    initial_count: int = Field(default=10, ge=0, description="Initial count")

class InventoryResponse(BaseModel):
    """Standard response model for inventory"""
    book_id: int
    count: int
    available: bool = Field(description="Is book in stock")
    
    class Config:
        from_attributes = True

class UpdateQuantityRequest(BaseModel):
    """Request to update inventory quantity"""
    quantity: int = Field(..., ne=0, description="Positive to add, negative to subtract")

class ReserveRequest(BaseModel):
    """Request to reserve/borrow copies"""
    quantity: int = Field(..., gt=0, description="Number of copies to reserve")

class ReserveResponse(BaseModel):
    """Response after reservation"""
    book_id: int
    reserved_quantity: int
    remaining_count: int
    
    class Config:
        from_attributes = True

class BulkInventoryResponse(BaseModel):
    """Response for bulk inventory check"""
    inventories: List[InventoryResponse]
    total_count: int = 0

class HealthCheckResponse(BaseModel):
    """Health check response"""
    status: str = "healthy"
    redis_connected: bool
    service: str = "inventory-service"