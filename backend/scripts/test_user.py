
from uuid import uuid4

from app.core.database import SessionLocal
from app.models.user import User

db = SessionLocal()

try:
    user = User(
        email=f"test_{uuid4().hex[:8]}@twiggygenie.com",
        full_name="Twiggy Test User",
        diet="veg",
        allergens=[],
        city="Bengaluru",
        default_budget=500,
        is_active=True
    )

    db.add(user)
    db.commit()
    db.refresh(user)

    print("Test user created successfully!")
    print("User ID:", user.id)

except Exception as e:
    db.rollback()
    print("Error:", e)

finally:
    db.close()
