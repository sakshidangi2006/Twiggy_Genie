import uuid
from datetime import datetime
from sqlalchemy import (
    Uuid,
    String,
    Integer,
    Float,
    ForeignKey,
    DateTime,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base
from app.models.order_items import OrderItem
from app.models.restaurant import Restaurant
from app.models.user import User
from decimal import Decimal
from sqlalchemy import Numeric

class Order(Base):
    __tablename__ = "orders"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        primary_key=True,
        default=uuid.uuid4
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("users.id"),
        index=True,
        nullable=False
    )

    restaurant_id: Mapped[str] = mapped_column(
        String(10),
        ForeignKey("restaurants.id"),
        nullable=False
    )

    cart_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid,
        ForeignKey("carts.id"),
        nullable=True
    )

    status: Mapped[str] = mapped_column(
        String(30),
        default="PLACED",
        index=True,
        nullable=False
    )
    total_amount: Mapped[Decimal] = mapped_column(
    Numeric(10, 2),
    nullable=False
    )
    
    delivery_address: Mapped[str] = mapped_column(
        String(500),
        nullable=False
    )

    delivery_latitude: Mapped[float | None] = mapped_column(
        Float,
        nullable=True
    )

    delivery_longitude: Mapped[float | None] = mapped_column(
        Float,
        nullable=True
    )

    estimated_delivery_minutes: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False
    )

    items: Mapped[list["OrderItem"]] = relationship(
        back_populates="order",
        cascade="all, delete-orphan"
    )

    user: Mapped["User"] = relationship()
    restaurant: Mapped["Restaurant"] = relationship()
