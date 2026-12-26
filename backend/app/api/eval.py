
import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import create_access_token
from app.models.user import User
from app.schemas.eval import (
    EvalTokenRequest,
    EvalTokenResponse,
)

router = APIRouter(
    prefix="/api/eval",
    tags=["Evaluation"],
)


@router.post(
    "/token",
    response_model=EvalTokenResponse,
)
def create_eval_token(
    payload: EvalTokenRequest,
    db: Session = Depends(get_db),
):
    try:
        user = User(
            email=f"eval_{uuid.uuid4().hex}@twiggy-genie.local",
            diet=payload.diet,
            allergens=payload.allergens,
            city=payload.city,
            address=payload.address,
            default_budget=payload.budget,
        )

        db.add(user)
        db.commit()
        db.refresh(user)

        token = create_access_token(str(user.id))

        return {"token": token}

    except Exception:
        db.rollback()

        raise HTTPException(
            status_code=500,
            detail="Could not create evaluation user.",
        )
