from uuid import UUID
from pydantic import BaseModel
from app.schemas.cart_items import CartItemResponse

class CartCreate(BaseModel):
    restaurant_id: str

class CartResponse(BaseModel):
    id: UUID
    user_id: UUID
    restaurant_id: str
    status: str
    items: list[CartItemResponse]
    total: int
