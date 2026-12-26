
import os

from dotenv import load_dotenv
from itsdangerous import URLSafeTimedSerializer

load_dotenv()

SECRET_KEY = os.getenv("ORDER_CONFIRMATION_SECRET")

if not SECRET_KEY:
    raise RuntimeError(
        "ORDER_CONFIRMATION_SECRET is missing from backend/.env"
    )

confirmation_serializer = URLSafeTimedSerializer(
    SECRET_KEY,
    salt="twiggy-genie-order-confirmation"
)

CONFIRMATION_EXPIRY_SECONDS = 300
