
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

class CartItemCreate(BaseModel):
    dish_id: str
    quantity: int = Field(default=1, ge=1)

class CartItemUpdate(BaseModel):
    quantity: int = Field(ge=1)

class CartItemResponse(BaseModel):
    id: UUID
    dish_id: str
    dish_name: str
    quantity: int
    unit_price: int
    subtotal: int

    model_config = ConfigDict(from_attributes=True)