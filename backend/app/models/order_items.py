import uuid
from sqlalchemy import (
    Numeric,
    Uuid,
    String,
    Integer,
    Float,
    ForeignKey,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base
from app.models.dish import Dish
from decimal import Decimal
from sqlalchemy import Numeric

class OrderItem(Base):
    __tablename__ = "order_items"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        primary_key=True,
        default=uuid.uuid4
    )

    order_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("orders.id"),
        index=True,
        nullable=False
    )

    dish_id: Mapped[str] = mapped_column(
        String(10),
        ForeignKey("dishes.id"),
        nullable=False
    )

    dish_name: Mapped[str] = mapped_column(
        String(200),
        nullable=False
    )

    quantity: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )

    unit_price: Mapped[Decimal] = mapped_column(
    Numeric(10, 2),
    nullable=False
    )

    subtotal: Mapped[Decimal] = mapped_column(
    Numeric(10, 2),
    nullable=False
    )

    order: Mapped["Order"] = relationship(
        back_populates="items"
    )

    dish: Mapped["Dish"] = relationship()
