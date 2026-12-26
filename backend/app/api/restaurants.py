
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.restaurant import Restaurant
from app.schemas.restaurant import RestaurantListResponse


router = APIRouter(
    prefix="/restaurants",
    tags=["Restaurants"]
)


@router.get("/", response_model=RestaurantListResponse)
def get_restaurants(
    city: str | None = Query(default=None),
    cuisine: str | None = Query(default=None),
    is_open: bool | None = Query(default=None),
    min_rating: float | None = Query(default=None, ge=0, le=5),
    price_band: int | None = Query(default=None, ge=1, le=3),
    db: Session = Depends(get_db)
):
    # Start with all restaurants
    query = db.query(Restaurant)

    # Filter by city
    if city:
        query = query.filter(
            Restaurant.city.ilike(f"%{city}%")
        )

    # Filter by cuisine
    if cuisine:
        query = query.filter(
            Restaurant.cuisine.ilike(f"%{cuisine}%")
        )

    # Filter by availability
    if is_open is not None:
        query = query.filter(
            Restaurant.is_open == is_open
        )

    # Filter by minimum rating
    if min_rating is not None:
        query = query.filter(
            Restaurant.rating >= min_rating
        )

    # Filter by price category
    if price_band is not None:
        query = query.filter(
            Restaurant.price_band == price_band
        )

    # Execute query
    restaurants = query.all()

    return {
        "total": len(restaurants),
        "restaurants": restaurants
    }
