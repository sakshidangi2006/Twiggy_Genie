
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user

from app.models.user import User
from app.models.restaurant import Restaurant
from app.models.dish import Dish
from app.models.cart import Cart
from app.models.cart_items import CartItem

from app.schemas.cart import CartCreate, CartResponse
from app.schemas.cart_items import (
    CartItemCreate,
    CartItemUpdate
)
from app.services.order_service import validate_diet_and_allergens


router = APIRouter(
    prefix="/carts",
    tags=["Carts"]
)


def get_owned_cart(
    cart_id: UUID,
    user_id: UUID,
    db: Session
):
    cart = db.query(Cart).filter(
        Cart.id == cart_id,
        Cart.user_id == user_id
    ).first()

    if not cart:
        raise HTTPException(
            status_code=404,
            detail="Cart not found"
        )

    if cart.status != "active":
        raise HTTPException(
            status_code=400,
            detail="This cart is no longer active"
        )

    return cart


def build_cart_response(cart: Cart):
    items = []
    total = 0

    for item in cart.items:
        unit_price = item.dish.price
        subtotal = unit_price * item.quantity

        total += subtotal

        items.append({
            "id": item.id,
            "dish_id": item.dish_id,
            "dish_name": item.dish.name,
            "quantity": item.quantity,
            "unit_price": unit_price,
            "subtotal": subtotal
        })

    return {
        "id": cart.id,
        "user_id": cart.user_id,
        "restaurant_id": cart.restaurant_id,
        "status": cart.status,
        "items": items,
        "total": total
    }


# 1. Create a cart
@router.post(
    "/",
    response_model=CartResponse,
    status_code=201
)
def create_cart(
    request: CartCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    restaurant = db.query(Restaurant).filter(
        Restaurant.id == request.restaurant_id
    ).first()

    if not restaurant:
        raise HTTPException(
            status_code=404,
            detail="Restaurant not found"
        )

    if not restaurant.is_open:
        raise HTTPException(status_code=400, detail="This restaurant is currently closed.")

    cart = Cart(
        user_id=current_user.id,
        restaurant_id=restaurant.id,
        status="active"
    )

    db.add(cart)
    db.commit()
    db.refresh(cart)

    return build_cart_response(cart)


# 2. Add a dish to cart
@router.post(
    "/{cart_id}/items",
    response_model=CartResponse
)
def add_item_to_cart(
    cart_id: UUID,
    request: CartItemCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    cart = get_owned_cart(
        cart_id,
        current_user.id,
        db
    )

    dish = db.query(Dish).filter(
        Dish.id == request.dish_id
    ).first()

    if not dish:
        raise HTTPException(
            status_code=404,
            detail="Dish not found"
        )

    if dish.restaurant_id != cart.restaurant_id:
        raise HTTPException(
            status_code=400,
            detail="Dish does not belong to this cart's restaurant"
        )

    validate_diet_and_allergens(current_user, dish)

    existing_item = db.query(CartItem).filter(
        CartItem.cart_id == cart.id,
        CartItem.dish_id == dish.id
    ).first()

    if existing_item:
        existing_item.quantity += request.quantity
    else:
        new_item = CartItem(
            cart_id=cart.id,
            dish_id=dish.id,
            quantity=request.quantity
        )
        db.add(new_item)

    db.commit()
    db.refresh(cart)

    return build_cart_response(cart)


# 3. View cart
@router.get(
    "/{cart_id}",
    response_model=CartResponse
)
def view_cart(
    cart_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    cart = get_owned_cart(
        cart_id,
        current_user.id,
        db
    )

    return build_cart_response(cart)


# 4. Update item quantity
@router.patch(
    "/{cart_id}/items/{item_id}",
    response_model=CartResponse
)
def update_cart_item(
    cart_id: UUID,
    item_id: UUID,
    request: CartItemUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    cart = get_owned_cart(
        cart_id,
        current_user.id,
        db
    )

    item = db.query(CartItem).filter(
        CartItem.id == item_id,
        CartItem.cart_id == cart.id
    ).first()

    if not item:
        raise HTTPException(
            status_code=404,
            detail="Cart item not found"
        )

    validate_diet_and_allergens(current_user, item.dish)
    item.quantity = request.quantity

    db.commit()
    db.refresh(cart)

    return build_cart_response(cart)


# 5. Remove item from cart
@router.delete(
    "/{cart_id}/items/{item_id}",
    response_model=CartResponse
)
def remove_cart_item(
    cart_id: UUID,
    item_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    cart = get_owned_cart(
        cart_id,
        current_user.id,
        db
    )

    item = db.query(CartItem).filter(
        CartItem.id == item_id,
        CartItem.cart_id == cart.id
    ).first()

    if not item:
        raise HTTPException(
            status_code=404,
            detail="Cart item not found"
        )

    db.delete(item)
    db.commit()
    db.refresh(cart)

    return build_cart_response(cart)
