from sqlalchemy import (
    String,
    Float,
    Boolean,
    Integer,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base

class Restaurant(Base):
    __tablename__ = "restaurants"

    # Primary key from the provided dataset
    id: Mapped[str] = mapped_column(
        String(10),
        primary_key=True
    )

    name: Mapped[str] = mapped_column(
        String(200),
        nullable=False
    )

    city: Mapped[str] = mapped_column(
        String(100),
        index=True,
        nullable=False
    )

    cuisine: Mapped[str] = mapped_column(
        String(100),
        index=True,
        nullable=False
    )

    description: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    lat: Mapped[float] = mapped_column(
        Float,
        nullable=False
    )

    lng: Mapped[float] = mapped_column(
        Float,
        nullable=False
    )

    rating: Mapped[float] = mapped_column(
        Float,
        nullable=False
    )

    open_hours: Mapped[str] = mapped_column(
        String(50),
        nullable=False
    )

    is_open: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        index=True,
        nullable=False
    )

    price_band: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )

    # Relationship with dishes
    dishes: Mapped[list["Dish"]] = relationship(
        back_populates="restaurant",
        cascade="all, delete-orphan"
    )
