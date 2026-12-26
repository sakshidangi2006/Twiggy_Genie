
from sqlalchemy.orm import Session

from mcp.server.auth.middleware.auth_context import get_access_token

from app.core.database import SessionLocal
from app.models.restaurant import Restaurant
from app.models.dish import Dish


def get_menu(
    restaurant_id: str,
    veg_type: str | None = None,
    jain_friendly: bool | None = None,
    max_price: int | None = None,
    min_rating: float | None = None
) -> dict:
    """
    Get a restaurant's menu with optional dietary and price filters.

    veg_type: veg or nonveg
    jain_friendly: Filter Jain-friendly dishes.
    max_price: Maximum dish price.
    min_rating: Minimum dish rating.
    """

    # Require an authenticated MCP user
    access_token = get_access_token()

    if access_token is None or access_token.subject is None:
        raise ValueError("Authentication required.")

    # Validate filters
    if veg_type is not None:
        veg_type = veg_type.lower()

        if veg_type not in ["veg", "nonveg"]:
            raise ValueError(
                "veg_type must be either 'veg' or 'nonveg'."
            )

    if max_price is not None and max_price < 0:
        raise ValueError("max_price cannot be negative.")

    if min_rating is not None and not 0 <= min_rating <= 5:
        raise ValueError("min_rating must be between 0 and 5.")

    db: Session = SessionLocal()

    try:
        # Find restaurant
        restaurant = db.query(Restaurant).filter(
            Restaurant.id == restaurant_id
        ).first()

        if not restaurant:
            raise ValueError("Restaurant not found.")

        # Find restaurant dishes
        query = db.query(Dish).filter(
            Dish.restaurant_id == restaurant_id
        )

        # Apply filters
        if veg_type:
            query = query.filter(
                Dish.veg_type == veg_type
            )

        if jain_friendly is not None:
            query = query.filter(
                Dish.jain_friendly == jain_friendly
            )

        if max_price is not None:
            query = query.filter(
                Dish.price <= max_price
            )

        if min_rating is not None:
            query = query.filter(
                Dish.rating >= min_rating
            )

        dishes = query.order_by(Dish.rating.desc()).all()

        return {
            "restaurant_id": restaurant.id,
            "restaurant_name": restaurant.name,
            "total_dishes": len(dishes),
            "dishes": [
                {
                    "id": dish.id,
                    "name": dish.name,
                    "veg_type": dish.veg_type,
                    "jain_friendly": dish.jain_friendly,
                    "spice_level": dish.spice_level,
                    "allergens": dish.allergens,
                    "price": dish.price,
                    "prep_minutes": dish.prep_minutes,
                    "rating": dish.rating
                }
                for dish in dishes
            ]
        }

    finally:
        db.close()
