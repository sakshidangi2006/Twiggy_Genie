import uuid
from datetime import datetime, timezone

from decimal import Decimal

from fastapi import HTTPException
from itsdangerous import BadSignature, SignatureExpired
from sqlalchemy.orm import Session

from mcp.server.auth.middleware.auth_context import get_access_token

from app.core.database import SessionLocal
from app.core.confirmation import (
    confirmation_serializer,
    CONFIRMATION_EXPIRY_SECONDS
)
from app.models.user import User
from app.models.cart import Cart
from app.models.order import Order
from app.models.order_items import OrderItem
from app.services.order_service import build_order_preview


def get_authenticated_user_id() -> uuid.UUID:
    """Get the authenticated user's ID from the MCP bearer token."""

    access_token = get_access_token()

    if access_token is None or access_token.subject is None:
        raise ValueError("Authentication required.")

    try:
        return uuid.UUID(access_token.subject)
    except ValueError:
        raise ValueError("Invalid authenticated user.")


def get_authenticated_user(db: Session, user_id: uuid.UUID) -> User:
    user = db.get(User, user_id)

    if not user or not user.is_active:
        raise ValueError("User not found or inactive.")

    return user


def get_user_cart(
    cart_id: uuid.UUID,
    user_id: uuid.UUID,
    db: Session
) -> Cart:
    cart = db.query(Cart).filter(
        Cart.id == cart_id,
        Cart.user_id == user_id
    ).with_for_update().first()

    if not cart:
        raise ValueError("Cart not found.")

    return cart


def get_user_order(
    order_id: uuid.UUID,
    user_id: uuid.UUID,
    db: Session
) -> Order:
    order = db.query(Order).filter(
        Order.id == order_id,
        Order.user_id == user_id
    ).first()

    if not order:
        raise ValueError("Order not found.")

    return order


def parse_uuid(value: str, field_name: str) -> uuid.UUID:
    try:
        return uuid.UUID(value)
    except (ValueError, TypeError):
        raise ValueError(f"Invalid {field_name}.")


def build_order_response(order: Order) -> dict:
    """Convert an order into a JSON-serializable response."""

    return {
        "id": str(order.id),
        "user_id": str(order.user_id),
        "restaurant_id": order.restaurant_id,
        "status": order.status,
        "total_amount": str(order.total_amount),
        "delivery_address": order.delivery_address,
        "estimated_delivery_minutes": order.estimated_delivery_minutes,
        "created_at": order.created_at.isoformat(),
        "updated_at": order.updated_at.isoformat(),
        "items": [
            {
                "id": str(item.id),
                "dish_id": item.dish_id,
                "dish_name": item.dish_name,
                "quantity": item.quantity,
                "unit_price": str(item.unit_price),
                "subtotal": str(item.subtotal)
            }
            for item in order.items
        ]
    }


def update_simulated_status(order: Order):
    """Update the simulated order lifecycle based on elapsed time."""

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


def create_preview_response(preview: dict, confirmation_id: str) -> dict:
    """Return a JSON-serializable order preview."""

    return {
        "confirmation_id": confirmation_id,
        "expires_in_seconds": CONFIRMATION_EXPIRY_SECONDS,
        "restaurant_id": preview["restaurant"].id,
        "restaurant_name": preview["restaurant"].name,
        "items": [
            {
                "dish_id": item["dish_id"],
                "dish_name": item["dish_name"],
                "quantity": item["quantity"],
                "unit_price": str(item["unit_price"]),
                "subtotal": str(item["subtotal"])
            }
            for item in preview["items"]
        ],
        "item_total": str(preview["item_total"]),
        "delivery_fee": str(preview["delivery_fee"]),
        "total_amount": str(preview["total_amount"]),
        "estimated_delivery_minutes": preview[
            "estimated_delivery_minutes"
        ],
        "distance_km": preview["distance_km"],
        "exceeds_default_budget": preview["exceeds_default_budget"],
        "requires_extra_confirmation": preview[
            "requires_extra_confirmation"
        ]
    }


def preview_order(cart_id: str) -> dict:
    """
    Preview the authenticated user's cart.

    Generates a signed, time-limited confirmation ID.
    This tool does not place an order.
    """

    user_id = get_authenticated_user_id()
    parsed_cart_id = parse_uuid(cart_id, "cart ID")

    db = SessionLocal()

    try:
        user = get_authenticated_user(db, user_id)

        cart = get_user_cart(
            parsed_cart_id,
            user_id,
            db
        )

        try:
            preview = build_order_preview(
                cart,
                user
            )
        except HTTPException as exc:
            raise ValueError(str(exc.detail))

        payload = {
            "user_id": str(user.id),
            "cart_id": str(cart.id),
            "fingerprint": preview["fingerprint"],
            "delivery_address": preview["delivery_address"],
            "total_amount": str(preview["total_amount"])
        }

        confirmation_id = confirmation_serializer.dumps(payload)

        return create_preview_response(
            preview,
            confirmation_id
        )

    finally:
        db.close()


def place_order(
    cart_id: str,
    confirmation_id: str,
    confirm_over_2000: bool = False,
    confirm_budget_override: bool = False
) -> dict:
    """
    Place an order only with a valid, unexpired preview confirmation ID.

    Explicit confirmation is required for orders above ₹2,000
    and for orders exceeding the user's default budget.
    """

    user_id = get_authenticated_user_id()
    parsed_cart_id = parse_uuid(cart_id, "cart ID")

    if not confirmation_id:
        raise ValueError("A confirmation ID is required.")

    try:
        payload = confirmation_serializer.loads(
            confirmation_id,
            max_age=CONFIRMATION_EXPIRY_SECONDS
        )

    except SignatureExpired:
        raise ValueError("Confirmation expired. Preview the order again.")

    except BadSignature:
        raise ValueError("Invalid confirmation ID.")

    if payload.get("user_id") != str(user_id):
        raise ValueError("Confirmation does not belong to you.")

    if payload.get("cart_id") != str(parsed_cart_id):
        raise ValueError("Confirmation does not match this cart.")

    db = SessionLocal()

    try:
        user = get_authenticated_user(db, user_id)

        cart = get_user_cart(
            parsed_cart_id,
            user_id,
            db
        )

        if cart.status != "active":
            raise ValueError("Cart is no longer active.")

        if payload.get("delivery_address") != user.address:
            raise ValueError("Delivery address changed. Preview the order again.")

        try:
            preview = build_order_preview(
                cart,
                user
            )
        except HTTPException as exc:
            raise ValueError(str(exc.detail))

        if preview["fingerprint"] != payload.get("fingerprint"):
            raise ValueError("Cart changed. Preview the order again.")

        if str(preview["total_amount"]) != payload.get("total_amount"):
            raise ValueError("Amount changed. Preview the order again.")

        if (
            preview["requires_extra_confirmation"]
            and not confirm_over_2000
        ):
            raise ValueError(
                "Explicit confirmation is required for orders above ₹2,000."
            )

        if (
            preview["exceeds_default_budget"]
            and not confirm_budget_override
        ):
            raise ValueError(
                "Explicit confirmation is required to exceed your budget."
            )

        order = Order(
            user_id=user.id,
            restaurant_id=cart.restaurant_id,
            cart_id=cart.id,
            status="PLACED",
            total_amount=preview["total_amount"],
            delivery_address=preview["delivery_address"],
            delivery_latitude=user.latitude,
            delivery_longitude=user.longitude,
            estimated_delivery_minutes=preview[
                "estimated_delivery_minutes"
            ]
        )

        db.add(order)
        db.flush()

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

        cart.status = "ordered"

        db.commit()
        db.refresh(order)

        return build_order_response(order)

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


def track_order(order_id: str) -> dict:
    """Track an order belonging to the authenticated user."""

    user_id = get_authenticated_user_id()
    parsed_order_id = parse_uuid(order_id, "order ID")

    db = SessionLocal()

    try:
        order = get_user_order(
            parsed_order_id,
            user_id,
            db
        )

        old_status = order.status

        update_simulated_status(order)

        if order.status != old_status:
            db.commit()
            db.refresh(order)

        return {
            "order_id": str(order.id),
            "status": order.status,
            "estimated_delivery_minutes": (
                order.estimated_delivery_minutes
            ),
            "created_at": order.created_at.isoformat(),
            "updated_at": order.updated_at.isoformat()
        }

    finally:
        db.close()


def cancel_order(order_id: str) -> dict:
    """Cancel an order if it is still in PLACED or ACCEPTED status."""

    user_id = get_authenticated_user_id()
    parsed_order_id = parse_uuid(order_id, "order ID")

    db = SessionLocal()

    try:
        order = get_user_order(
            parsed_order_id,
            user_id,
            db
        )

        update_simulated_status(order)

        if order.status not in ["PLACED", "ACCEPTED"]:
            raise ValueError(
                "This order can no longer be cancelled."
            )

        order.status = "CANCELLED"

        db.commit()
        db.refresh(order)

        return build_order_response(order)

    finally:
        db.close()