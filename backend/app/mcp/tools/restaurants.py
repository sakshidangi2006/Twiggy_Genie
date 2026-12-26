
from sqlalchemy.orm import Session

from mcp.server.auth.middleware.auth_context import get_access_token

from app.core.database import SessionLocal
from app.models.restaurant import Restaurant
from app.models.dish import Dish


def search_restaurants(
    city: str | None = None,
    cuisine: str | None = None,
    is_open: bool | None = None,
    min_rating: float | None = None,
    price_band: int | None = None,
    has_vegetarian_options: bool | None = None,
    limit: int = 10
) -> dict:
    """
    Search restaurants using optional filters.

    Filters:
    - city: Restaurant city.
    - cuisine: Cuisine type. Do not use "vegetarian" as a cuisine.
    - is_open: Whether the restaurant is currently available.
    - min_rating: Minimum restaurant rating (0-5).
    - price_band: Price category (1-3).
    - has_vegetarian_options: If true, only return restaurants
      having at least one vegetarian dish.
    - limit: Maximum number of results (1-50).

    Note: Vegetarian options do not imply that the entire
    restaurant menu is exclusively vegetarian.
    """

    # Verify authenticated MCP user
    access_token = get_access_token()

    if access_token is None or access_token.subject is None:
        raise ValueError("Authentication required.")

    # Validate inputs
    if min_rating is not None and not 0 <= min_rating <= 5:
        raise ValueError("min_rating must be between 0 and 5.")

    if price_band is not None and price_band not in (1, 2, 3):
        raise ValueError("price_band must be 1, 2, or 3.")

    if not 1 <= limit <= 50:
        raise ValueError("limit must be between 1 and 50.")

    db: Session = SessionLocal()

    try:
        query = db.query(Restaurant)

        if city:
            query = query.filter(
                Restaurant.city.ilike(f"%{city}%")
            )

        if cuisine:
            query = query.filter(
                Restaurant.cuisine.ilike(f"%{cuisine}%")
            )

        if is_open is not None:
            query = query.filter(
                Restaurant.is_open == is_open
            )

        if min_rating is not None:
            query = query.filter(
                Restaurant.rating >= min_rating
            )

        if price_band is not None:
            query = query.filter(
                Restaurant.price_band == price_band
            )

        # Filter restaurants that have at least one vegetarian dish.
        if has_vegetarian_options is True:
            query = query.filter(
                Restaurant.id.in_(
                    db.query(Dish.restaurant_id)
                    .filter(Dish.veg_type.ilike("veg"))
                    .distinct()
                )
            )

        # Filter restaurants without vegetarian dishes.
        elif has_vegetarian_options is False:
            query = query.filter(
                ~Restaurant.id.in_(
                    db.query(Dish.restaurant_id)
                    .filter(Dish.veg_type.ilike("veg"))
                    .distinct()
                )
            )

        total = query.count()

        restaurants = (
            query
            .order_by(Restaurant.rating.desc())
            .limit(limit)
            .all()
        )

        return {
            "total": total,
            "returned": len(restaurants),
            "restaurants": [
                {
                    "id": restaurant.id,
                    "name": restaurant.name,
                    "city": restaurant.city,
                    "cuisine": restaurant.cuisine,
                    "description": restaurant.description,
                    "rating": restaurant.rating,
                    "is_open": restaurant.is_open,
                    "price_band": restaurant.price_band,
                    "open_hours": restaurant.open_hours,
                    "has_vegetarian_options": True
                }
                for restaurant in restaurants
            ]
        }

    finally:
        db.close()
