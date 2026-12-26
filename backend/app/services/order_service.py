import math
from decimal import Decimal

from fastapi import HTTPException

DELIVERY_FEE = Decimal("30.00")


def calculate_distance_km(lat1, lon1, lat2, lon2):
    """Calculate straight-line distance using the Haversine formula."""

    earth_radius = 6371

    lat1 = math.radians(lat1)
    lon1 = math.radians(lon1)
    lat2 = math.radians(lat2)
    lon2 = math.radians(lon2)

    dlat = lat2 - lat1
    dlon = lon2 - lon1

    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(lat1)
        * math.cos(lat2)
        * math.sin(dlon / 2) ** 2
    )

    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))

    return earth_radius * c



def validate_diet_and_allergens(user, dish):
    """Enforce the authenticated user's diet and allergen restrictions."""

    diet = (user.diet or "").strip().lower().replace("-", "")
    veg_type = (dish.veg_type or "").strip().lower().replace("-", "")

    allowed_diets = {"veg", "jain", "eggetarian", "nonveg"}

    if diet not in allowed_diets:
        raise HTTPException(
            status_code=400,
            detail="Invalid dietary preference on user profile."
        )

    if diet == "veg" and veg_type != "veg":
        raise HTTPException(
            status_code=400,
            detail=f"{dish.name} does not match your vegetarian preference."
        )

    if diet == "jain":
        if veg_type != "veg" or not dish.jain_friendly:
            raise HTTPException(
                status_code=400,
                detail=f"{dish.name} is not Jain-friendly."
            )

    if diet == "eggetarian":
        if veg_type not in {"veg", "egg", "eggetarian"}:
            raise HTTPException(
                status_code=400,
                detail=f"{dish.name} does not match your eggetarian preference."
            )

    user_allergens = {
        str(item).strip().lower()
        for item in (user.allergens or [])
        if str(item).strip()
    }

    dish_allergens = {
        str(item).strip().lower()
        for item in (dish.allergens or [])
        if str(item).strip()
    }

    matching_allergens = user_allergens.intersection(dish_allergens)

    if matching_allergens:
        raise HTTPException(
            status_code=400,
            detail={
                "message": f"{dish.name} contains your restricted allergens.",
                "allergens": sorted(matching_allergens)
            }
        )

def build_order_preview(cart, user, delivery_address=None):
    if cart.status != "active":
        raise HTTPException(
            status_code=400,
            detail="This cart is no longer active."
        )

    if not cart.items:
        raise HTTPException(
            status_code=400,
            detail="Your cart is empty."
        )

    restaurant = cart.restaurant

    if not restaurant.is_open:
        raise HTTPException(
            status_code=400,
            detail="This restaurant is currently closed."
        )

    address = delivery_address or user.address

    if not address:
        raise HTTPException(
            status_code=400,
            detail="Please provide a delivery address."
        )

    item_total = Decimal("0.00")
    items = []
    fingerprint = []
    max_prep_minutes = 0

    for cart_item in cart.items:
        dish = cart_item.dish

        validate_diet_and_allergens(user, dish)

        quantity = cart_item.quantity
        unit_price = Decimal(str(dish.price))
        subtotal = unit_price * quantity

        item_total += subtotal
        max_prep_minutes = max(
            max_prep_minutes,
            dish.prep_minutes
        )

        items.append({
            "dish_id": dish.id,
            "dish_name": dish.name,
            "quantity": quantity,
            "unit_price": unit_price,
            "subtotal": subtotal
        })

        fingerprint.append({
            "dish_id": dish.id,
            "quantity": quantity,
            "unit_price": str(unit_price)
        })

    total_amount = item_total + DELIVERY_FEE

    budget = user.default_budget
    exceeds_default_budget = (
        budget is not None
        and total_amount > Decimal(str(budget))
    )

    distance_km = None

    if (
        user.latitude is not None
        and user.longitude is not None
        and restaurant.lat is not None
        and restaurant.lng is not None
    ):
        distance_km = calculate_distance_km(
            user.latitude,
            user.longitude,
            restaurant.lat,
            restaurant.lng
        )

        travel_minutes = math.ceil(
            (distance_km / 20) * 60
        ) + 10

    else:
        travel_minutes = 30

    estimated_delivery_minutes = (
        max_prep_minutes + travel_minutes
    )

    return {
        "cart": cart,
        "restaurant": restaurant,
        "items": items,
        "fingerprint": fingerprint,
        "delivery_address": address,
        "item_total": item_total,
        "delivery_fee": DELIVERY_FEE,
        "total_amount": total_amount,
        "estimated_delivery_minutes": estimated_delivery_minutes,
        "distance_km": (
            round(distance_km, 2)
            if distance_km is not None
            else None
        ),
        "exceeds_default_budget": exceeds_default_budget,
        "requires_extra_confirmation": (
            total_amount > Decimal("2000.00")
        )
    }