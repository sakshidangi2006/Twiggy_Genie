
import os

from dotenv import load_dotenv
from itsdangerous import URLSafeTimedSerializer
from itsdangerous.exc import BadSignature, SignatureExpired

load_dotenv()

AUTH_SECRET_KEY = os.getenv("AUTH_SECRET_KEY")

if not AUTH_SECRET_KEY:
    raise RuntimeError("AUTH_SECRET_KEY is missing from backend/.env")

ACCESS_TOKEN_EXPIRE_SECONDS = 60 * 60 * 24  # 24 hours

auth_serializer = URLSafeTimedSerializer(
    AUTH_SECRET_KEY,
    salt="twiggy-genie-auth"
)


def create_access_token(user_id: str) -> str:
    """Generate a signed access token for a user."""

    payload = {
        "sub": str(user_id),
        "type": "access"
    }

    return auth_serializer.dumps(payload)


def verify_access_token(token: str) -> str | None:
    """Verify token and return user ID, or None if invalid/expired."""

    try:
        payload = auth_serializer.loads(
            token,
            max_age=ACCESS_TOKEN_EXPIRE_SECONDS
        )

        if payload.get("type") != "access":
            return None

        return payload.get("sub")

    except (BadSignature, SignatureExpired):
        return None
