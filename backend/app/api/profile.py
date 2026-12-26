from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.models.user import User
from app.schemas.profile import ProfileUpdate, ProfileResponse

router = APIRouter(prefix="/profile", tags=["Profile"])

def serialize_profile(user: User) -> dict:
    return {
        "id": str(user.id),
        "email": user.email,
        "full_name": user.full_name,
        "diet": user.diet,
        "allergens": user.allergens or [],
        "city": user.city,
        "address": user.address,
        "latitude": user.latitude,
        "longitude": user.longitude,
        "default_budget": user.default_budget,
    }

@router.get("/me", response_model=ProfileResponse)
def get_my_profile(current_user: User = Depends(get_current_user)):
    return serialize_profile(current_user)

@router.patch("/me", response_model=ProfileResponse)
def update_my_profile(
    payload: ProfileUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    changes = payload.model_dump(exclude_unset=True)
    if "allergens" in changes and changes["allergens"] is not None:
        normalized = []
        seen = set()
        for value in changes["allergens"]:
            item = value.strip().lower()
            if item and item not in seen:
                normalized.append(item)
                seen.add(item)
        changes["allergens"] = normalized
    for key, value in changes.items():
        setattr(current_user, key, value)
    db.commit()
    db.refresh(current_user)
    return serialize_profile(current_user)
