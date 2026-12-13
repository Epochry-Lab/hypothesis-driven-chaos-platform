
from datetime import datetime

from pydantic import BaseModel, Field, ConfigDict


class InventoryCreate(BaseModel):
    product_id: str = Field(min_length=1)
    quantity: int = Field(gt=0)


class InventoryResponse(BaseModel):
    product_id: str
    total_stock: int
    reserved_stock: int
    available_stock: int


class ReservationCreate(BaseModel):
    order_id: str = Field(min_length=1)
    product_id: str = Field(min_length=1)
    quantity: int = Field(gt=0)


class ReservationResponse(BaseModel):
    id: int
    order_id: str
    product_id: str
    quantity: int
    status: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
