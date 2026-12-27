
import logging
import uuid

from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, Field

from app.core.dependencies import get_current_user
from app.agents.genie import run_genie

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/api/v1/chat",
    tags=["AI Assistant"],
)

bearer_scheme = HTTPBearer()


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)
    conversation_id: str | None = Field(default=None, max_length=100)
    cart_id: uuid.UUID | None = None


class ChatResponse(BaseModel):
    reply: str
    conversation_id: str
    tool_trace: list[dict] = Field(default_factory=list)
    active_cart_id: str | None = None


@router.post("/", response_model=ChatResponse)
async def chat_with_genie(
    payload: ChatRequest,
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    current_user=Depends(get_current_user),
):
    conversation_id = payload.conversation_id or str(uuid.uuid4())

    user_profile = {
        "diet": current_user.diet,
        "allergens": current_user.allergens or [],
        "city": current_user.city,
        "default_budget": current_user.default_budget,
        "address": current_user.address,
    }

    try:
        result = await run_genie(
            user_id=str(current_user.id),
            bearer_token=credentials.credentials,
            conversation_id=conversation_id,
            message=payload.message,
            user_profile=user_profile,
            initial_cart_id=(
                str(payload.cart_id)
                if payload.cart_id
                else None
            ),
        )

        return ChatResponse(**result)

    except Exception as exc:
        logger.exception("Twiggy Genie chat request failed.")

        raise HTTPException(
            status_code=502,
            detail="Twiggy Genie could not process your request. Please try again.",
        ) from exc
