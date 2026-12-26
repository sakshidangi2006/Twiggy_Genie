
from datetime import datetime, timezone
from uuid import UUID
import logging

from fastapi import APIRouter, Depends, HTTPException
from itsdangerous import BadSignature, SignatureExpired
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.core.confirmation import (
    confirmation_serializer,
    CONFIRMATION_EXPIRY_SECONDS
)

from app.models.user import User
from app.models.cart import Cart
from app.models.order import Order
from app.models.order_items import OrderItem

from app.schemas.order import (
    OrderPreviewRequest,
    OrderPreviewResponse,
    PlaceOrderRequest,
    OrderResponse,
    OrderTrackingResponse
)

from app.services.order_service import build_order_preview


logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/orders",
    tags=["Orders"]
)


# Get a cart belonging to the authenticated user
def get_user_cart(
    cart_id: UUID,
    user_id: UUID,
    db: Session
):
    cart = db.query(Cart).filter(
        Cart.id == cart_id,
        Cart.user_id == user_id
    ).with_for_update().first()

    if not cart:
        raise HTTPException(
            status_code=404,
            detail="Cart not found"
        )

    return cart


# Get an order belonging to the authenticated user
def get_user_order(
    order_id: UUID,
    user_id: UUID,
    db: Session
):
    order = db.query(Order).filter(
        Order.id == order_id,
        Order.user_id == user_id
    ).first()

    if not order:
        raise HTTPException(
            status_code=404,
            detail="Order not found"
        )

    return order


# 1. Preview order
@router.post(
    "/preview",
    response_model=OrderPreviewResponse
)
def preview_order(
    request: OrderPreviewRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    cart = get_user_cart(
        request.cart_id,
        current_user.id,
        db
    )

    if cart.status != "active":
        raise HTTPException(
            status_code=400,
            detail="Cart is no longer active."
        )

    preview = build_order_preview(
        cart,
        current_user,
        current_user.address
    )

    payload = {
        "user_id": str(current_user.id),
        "cart_id": str(cart.id),
        "fingerprint": preview["fingerprint"],
        "delivery_address": preview["delivery_address"],
        "total_amount": str(preview["total_amount"])
    }

    confirmation_id = confirmation_serializer.dumps(payload)

    return {
        "confirmation_id": confirmation_id,
        "expires_in_seconds": CONFIRMATION_EXPIRY_SECONDS,
        "restaurant_id": preview["restaurant"].id,
        "restaurant_name": preview["restaurant"].name,
        "items": preview["items"],
        "item_total": preview["item_total"],
        "delivery_fee": preview["delivery_fee"],
        "total_amount": preview["total_amount"],
        "estimated_delivery_minutes": preview["estimated_delivery_minutes"],
        "distance_km": preview["distance_km"],
        "exceeds_default_budget": preview["exceeds_default_budget"],
        "requires_extra_confirmation": preview["requires_extra_confirmation"]
    }


# 2. Place order
@router.post(
    "/",
    response_model=OrderResponse,
    status_code=201
)
def place_order(
    request: PlaceOrderRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # Verify confirmation token
    try:
        payload = confirmation_serializer.loads(
            request.confirmation_id,
            max_age=CONFIRMATION_EXPIRY_SECONDS
        )

    except SignatureExpired:
        raise HTTPException(
            status_code=400,
            detail="Confirmation expired. Preview again."
        )

    except BadSignature:
        raise HTTPException(
            status_code=400,
            detail="Invalid confirmation ID."
        )

    # Verify confirmation belongs to authenticated user
    if payload.get("user_id") != str(current_user.id):
        raise HTTPException(
            status_code=403,
            detail="Confirmation does not belong to you."
        )

    if payload.get("cart_id") != str(request.cart_id):
        raise HTTPException(
            status_code=400,
            detail="Confirmation does not match this cart."
        )

    cart = get_user_cart(
        request.cart_id,
        current_user.id,
        db
    )

    if cart.status != "active":
        raise HTTPException(
            status_code=400,
            detail="Cart is no longer active."
        )

    # Recalculate preview to detect cart or price changes
    if payload.get("delivery_address") != current_user.address:
        raise HTTPException(status_code=400, detail="Delivery address changed. Preview again.")

    preview = build_order_preview(
        cart,
        current_user
    )

    if preview["fingerprint"] != payload.get("fingerprint"):
        raise HTTPException(
            status_code=400,
            detail="Cart changed. Preview again."
        )

    if str(preview["total_amount"]) != payload.get("total_amount"):
        raise HTTPException(
            status_code=400,
            detail="Amount changed. Preview again."
        )

    # Require explicit confirmation above ₹2,000
    if (
        preview["requires_extra_confirmation"]
        and not request.confirm_over_2000
    ):
        raise HTTPException(
            status_code=400,
            detail="Explicit confirmation required for orders above ₹2,000."
        )

    # Require explicit budget override
    if (
        preview["exceeds_default_budget"]
        and not request.confirm_budget_override
    ):
        raise HTTPException(
            status_code=400,
            detail="Explicit budget override confirmation required."
        )

    try:
        order = Order(
            user_id=current_user.id,
            restaurant_id=cart.restaurant_id,
            cart_id=cart.id,
            status="PLACED",
            total_amount=preview["total_amount"],
            delivery_address=preview["delivery_address"],
            delivery_latitude=current_user.latitude,
            delivery_longitude=current_user.longitude,
            estimated_delivery_minutes=preview["estimated_delivery_minutes"]
        )

        db.add(order)

        # Insert parent order first to obtain its database ID
        db.flush()

        # Create order items
        for item in preview["items"]:
            db.add(
                OrderItem(
                    order_id=order.id,
                    dish_id=item["dish_id"],
                    dish_name=item["dish_name"],
                    quantity=item["quantity"],
                    unit_price=item["unit_price"],
                    subtotal=item["subtotal"]
                )
            )

        # Mark cart as ordered
        cart.status = "ordered"

        db.commit()
        db.refresh(order)

        return order

    except Exception as exc:
        db.rollback()

        logger.exception("Order placement failed for user %s", current_user.id)

        raise HTTPException(
            status_code=500,
            detail="Order placement failed. Please try again."
        ) from exc


# Update simulated order lifecycle
def update_simulated_status(order: Order):

    if order.status in ["CANCELLED", "DELIVERED"]:
        return

    created_at = order.created_at

    if created_at.tzinfo is None:
        created_at = created_at.replace(tzinfo=timezone.utc)

    elapsed = (
        datetime.now(timezone.utc) - created_at
    ).total_seconds() / 60

    eta = max(order.estimated_delivery_minutes, 1)

    if elapsed >= eta:
        order.status = "DELIVERED"

    elif elapsed >= eta * 0.75:
        order.status = "OUT_FOR_DELIVERY"

    elif elapsed >= eta * 0.35:
        order.status = "PREPARING"

    elif elapsed >= eta * 0.10:
        order.status = "ACCEPTED"

    else:
        order.status = "PLACED"


# 3. List authenticated user's order history
@router.get("/", response_model=list[OrderResponse])
def list_orders(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    limit: int = 20,
    offset: int = 0,
):
    limit = max(1, min(limit, 100))
    offset = max(0, offset)
    orders = (
        db.query(Order)
        .filter(Order.user_id == current_user.id)
        .order_by(Order.created_at.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )
    for order in orders:
        update_simulated_status(order)
    if orders:
        db.commit()
    return orders


# 3. Get order details
@router.get(
    "/{order_id}",
    response_model=OrderResponse
)
def get_order(
    order_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return get_user_order(
        order_id,
        current_user.id,
        db
    )


# 4. Track order
@router.get(
    "/{order_id}/track",
    response_model=OrderTrackingResponse
)
def track_order(
    order_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    order = get_user_order(
        order_id,
        current_user.id,
        db
    )

    old_status = order.status

    update_simulated_status(order)

    if order.status != old_status:
        db.commit()
        db.refresh(order)

    return {
        "order_id": order.id,
        "status": order.status,
        "estimated_delivery_minutes": order.estimated_delivery_minutes,
        "created_at": order.created_at,
        "updated_at": order.updated_at
    }


# 5. Cancel order
@router.post(
    "/{order_id}/cancel",
    response_model=OrderResponse
)
def cancel_order(
    order_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    order = get_user_order(
        order_id,
        current_user.id,
        db
    )

    # Refresh simulated lifecycle before checking cancellation
    update_simulated_status(order)

    if order.status not in ["PLACED", "ACCEPTED"]:
        raise HTTPException(
            status_code=400,
            detail="This order can no longer be cancelled."
        )

    order.status = "CANCELLED"

    db.commit()
    db.refresh(order)

    return order
