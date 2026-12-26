from pydantic import BaseModel, ConfigDict, Field
from typing import Literal

Diet = Literal["veg", "jain", "eggetarian", "nonveg"]

class ProfileUpdate(BaseModel):
    full_name: str | None = Field(default=None, max_length=100)
    diet: Diet | None = None
    allergens: list[str] | None = Field(default=None, max_length=20)
    city: str | None = Field(default=None, min_length=2, max_length=100)
    address: str | None = Field(default=None, max_length=500)
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)
    default_budget: int | None = Field(default=None, gt=0, le=100000)

class ProfileResponse(BaseModel):
    id: str
    email: str
    full_name: str | None
    diet: str
    allergens: list[str]
    city: str
    address: str | None
    latitude: float | None
    longitude: float | None
    default_budget: int

    model_config = ConfigDict(from_attributes=True)
