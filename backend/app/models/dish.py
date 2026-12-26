from sqlalchemy import (
    String,
    Integer,
    Float,
    Boolean,
    JSON,
    ForeignKey,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base

class Dish(Base):
    __tablename__ = "dishes"

    # Original dataset ID
    id: Mapped[str] = mapped_column(
        String(10),
        primary_key=True
    )

    # Restaurant relationship
    restaurant_id: Mapped[str] = mapped_column(
        String(10),
        ForeignKey("restaurants.id"),
        index=True,
        nullable=False
    )

    name: Mapped[str] = mapped_column(
        String(200),
        nullable=False
    )

    # Dietary classification: veg, egg, nonveg
    veg_type: Mapped[str] = mapped_column(
        String(20),
        index=True,
        nullable=False
    )

    jain_friendly: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False
    )

    spice_level: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )

    # Example: ["peanut", "dairy"]
    allergens: Mapped[list[str]] = mapped_column(
        JSON,
        default=list,
        nullable=False
    )

    price: Mapped[int] = mapped_column(
        Integer,
        index=True,
        nullable=False
    )

    prep_minutes: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )

    rating: Mapped[float] = mapped_column(
        Float,
        nullable=False
    )

    # Relationship with restaurant
    restaurant: Mapped["Restaurant"] = relationship(
        back_populates="dishes"
    )
