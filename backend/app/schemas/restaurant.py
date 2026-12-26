from pydantic import BaseModel, ConfigDict


class RestaurantResponse(BaseModel):
    id: str
    name: str
    city: str
    cuisine: str
    description: str
    rating: float
    price_band: int
    is_open: bool

    model_config = ConfigDict(from_attributes=True)


class RestaurantListResponse(BaseModel):
    total: int
    restaurants: list[RestaurantResponse]