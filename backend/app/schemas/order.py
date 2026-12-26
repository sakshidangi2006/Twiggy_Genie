
from datetime import datetime
from uuid import UUID
from decimal import Decimal

from pydantic import BaseModel, ConfigDict


class OrderPreviewRequest(BaseModel):
    cart_id: UUID
    delivery_address: str | None = None


class OrderPreviewItem(BaseModel):
    dish_id: str
    dish_name: str
    quantity: int
    unit_price: Decimal
    subtotal: Decimal


class OrderPreviewResponse(BaseModel):
    confirmation_id: str
    expires_in_seconds: int

    restaurant_id: str
    restaurant_name: str

    items: list[OrderPreviewItem]

    item_total: Decimal
    delivery_fee: Decimal
    total_amount: Decimal

    estimated_delivery_minutes: int
    distance_km: float | None

    exceeds_default_budget: bool
    requires_extra_confirmation: bool


class PlaceOrderRequest(BaseModel):
    cart_id: UUID
    confirmation_id: str
    confirm_over_2000: bool = False
    confirm_budget_override: bool = False


class OrderItemResponse(BaseModel):
    id: UUID
    dish_id: str
    dish_name: str
    quantity: int
    unit_price: Decimal
    subtotal: Decimal

    model_config = ConfigDict(from_attributes=True)


class OrderResponse(BaseModel):
    id: UUID
    user_id: UUID
    restaurant_id: str
    status: str
    total_amount: Decimal
    delivery_address: str
    estimated_delivery_minutes: int
    created_at: datetime
    updated_at: datetime
    items: list[OrderItemResponse]

    model_config = ConfigDict(from_attributes=True)


class OrderTrackingResponse(BaseModel):
    order_id: UUID
    status: str
    estimated_delivery_minutes: int
    created_at: datetime
    updated_at: datetime
