
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.restaurant import Restaurant
from app.models.dish import Dish
from app.schemas.dish import MenuResponse

router = APIRouter(
    prefix="/restaurants",
    tags=["Menus"]
)

@router.get("/{restaurant_id}/menu", response_model=MenuResponse)
def get_restaurant_menu(
    restaurant_id: str,
    veg_type: str | None = Query(default=None),
    jain_friendly: bool | None = Query(default=None),
    max_price: int | None = Query(default=None, ge=0),
    min_rating: float | None = Query(default=None, ge=0, le=5),
    db: Session = Depends(get_db)
):
    # Step 1: Find restaurant
    restaurant = db.query(Restaurant).filter(
        Restaurant.id == restaurant_id
    ).first()

    if not restaurant:
        raise HTTPException(
            status_code=404,
            detail="Restaurant not found"
        )

    # Step 2: Get dishes belonging to this restaurant
    dishes_query = db.query(Dish).filter(
        Dish.restaurant_id == restaurant_id
    )

    # Step 3: Apply optional filters
    if veg_type:
        veg_type = veg_type.lower()

        if veg_type not in ["veg", "nonveg"]:
            raise HTTPException(
                status_code=400,
                detail="veg_type must be either 'veg' or 'nonveg'"
            )

        dishes_query = dishes_query.filter(
            Dish.veg_type == veg_type
        )

    if jain_friendly is not None:
        dishes_query = dishes_query.filter(
            Dish.jain_friendly == jain_friendly
        )

    if max_price is not None:
        dishes_query = dishes_query.filter(
            Dish.price <= max_price
        )

    if min_rating is not None:
        dishes_query = dishes_query.filter(
            Dish.rating >= min_rating
        )

    # Step 4: Execute query
    dishes = dishes_query.all()

    # Step 5: Return response
    return {
        "restaurant_id": restaurant.id,
        "restaurant_name": restaurant.name,
        "total_dishes": len(dishes),
        "dishes": dishes
    }