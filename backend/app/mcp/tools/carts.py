
import uuid

from sqlalchemy.orm import Session

from mcp.server.auth.middleware.auth_context import get_access_token

from app.core.database import SessionLocal
from app.models.user import User
from app.models.restaurant import Restaurant
from app.models.dish import Dish
from app.models.cart import Cart
from app.models.cart_items import CartItem

from app.services.order_service import validate_diet_and_allergens


def get_authenticated_user_id() -> uuid.UUID:
    access_token = get_access_token()

    if access_token is None or access_token.subject is None:
        raise ValueError("Authentication required.")

    try:
        return uuid.UUID(access_token.subject)
    except ValueError:
        raise ValueError("Invalid authenticated user.")


def get_owned_cart(cart_id: uuid.UUID, user_id: uuid.UUID, db: Session) -> Cart:
    cart = db.query(Cart).filter(
        Cart.id == cart_id,
        Cart.user_id == user_id
    ).first()

    if not cart:
        raise ValueError("Cart not found.")

    if cart.status != "active":
        raise ValueError("This cart is no longer active.")

    return cart


def build_cart_response(cart: Cart) -> dict:
    items = []
    total = 0

    for item in cart.items:
        unit_price = item.dish.price
        subtotal = unit_price * item.quantity
        total += subtotal

        items.append({
            "item_id": str(item.id),
            "dish_id": item.dish_id,
            "dish_name": item.dish.name,
            "quantity": item.quantity,
            "unit_price": unit_price,
            "subtotal": subtotal,
            "allergens": item.dish.allergens,
            "veg_type": item.dish.veg_type,
            "jain_friendly": item.dish.jain_friendly
        })

    return {
        "cart_id": str(cart.id),
        "user_id": str(cart.user_id),
        "restaurant_id": cart.restaurant_id,
        "restaurant_name": cart.restaurant.name,
        "status": cart.status,
        "items": items,
        "total": total
    }


def add_to_cart(
    restaurant_id: str,
    dish_id: str,
    quantity: int = 1,
    cart_id: str | None = None
) -> dict:

    if quantity < 1 or quantity > 50:
        raise ValueError("Quantity must be between 1 and 50.")

    user_id = get_authenticated_user_id()
    db: Session = SessionLocal()

    try:
        user = db.query(User).filter(
            User.id == user_id,
            User.is_active.is_(True)
        ).first()

        if not user:
            raise ValueError("Authenticated user not found or inactive.")

        restaurant = db.query(Restaurant).filter(
            Restaurant.id == restaurant_id
        ).first()

        if not restaurant:
            raise ValueError("Restaurant not found.")

        if not restaurant.is_open:
            raise ValueError("This restaurant is currently closed.")

        dish = db.query(Dish).filter(
            Dish.id == dish_id
        ).first()

        if not dish:
            raise ValueError("Dish not found.")

        if dish.restaurant_id != restaurant_id:
            raise ValueError(
                "This dish does not belong to the selected restaurant."
            )

        # CRITICAL: validate before creating or modifying the cart.
        validate_diet_and_allergens(user, dish)

        if cart_id:
            try:
                parsed_cart_id = uuid.UUID(cart_id)
            except ValueError:
                raise ValueError("Invalid cart ID.")

            cart = get_owned_cart(parsed_cart_id, user_id, db)

            if cart.restaurant_id != restaurant_id:
                raise ValueError(
                    "The selected restaurant does not match this cart."
                )

        else:
            cart = Cart(
                user_id=user_id,
                restaurant_id=restaurant_id,
                status="active"
            )

            db.add(cart)
            db.flush()

        existing_item = db.query(CartItem).filter(
            CartItem.cart_id == cart.id,
            CartItem.dish_id == dish_id
        ).first()

        if existing_item:
            if existing_item.quantity + quantity > 50:
                raise ValueError(
                    "Maximum quantity of 50 per dish exceeded."
                )

            existing_item.quantity += quantity

        else:
            db.add(
                CartItem(
                    cart_id=cart.id,
                    dish_id=dish_id,
                    quantity=quantity
                )
            )

        db.commit()
        db.refresh(cart)

        return build_cart_response(cart)

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


def view_cart(cart_id: str) -> dict:
    user_id = get_authenticated_user_id()

    try:
        parsed_cart_id = uuid.UUID(cart_id)
    except ValueError:
        raise ValueError("Invalid cart ID.")

    db: Session = SessionLocal()

    try:
        cart = get_owned_cart(parsed_cart_id, user_id, db)
        return build_cart_response(cart)

    finally:
        db.close()
