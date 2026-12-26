import json
from pathlib import Path
from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from app.core.database import SessionLocal
from app.models.restaurant import Restaurant
from app.models.dish import Dish

DATA_DIR = (
    Path(__file__).resolve().parents[1]
    / "data"
    / "twiggy_genie_v1"
)


def load_json(filename):
    file_path = DATA_DIR / filename

    if not file_path.exists():
        raise FileNotFoundError(f"Dataset file not found: {file_path}")

    with file_path.open("r", encoding="utf-8") as file:
        return json.load(file)


def upsert_records(db, model, records):
    if not records:
        return

    statement = insert(model).values(records)

    update_values = {
        column.name: getattr(statement.excluded, column.name)
        for column in model.__table__.columns
        if column.name != "id"
    }

    statement = statement.on_conflict_do_update(
        index_elements=["id"],
        set_=update_values
    )

    db.execute(statement)


def seed_database():
    restaurants = load_json("restaurants.json")
    dishes = load_json("dishes.json")

    # Validate dataset before inserting anything.
    restaurant_ids = {r["id"] for r in restaurants}

    if len(restaurant_ids) != len(restaurants):
        raise ValueError("Duplicate restaurant IDs found!")

    dish_ids = {d["id"] for d in dishes}

    if len(dish_ids) != len(dishes):
        raise ValueError("Duplicate dish IDs found!")

    invalid_dishes = [
        d["id"] for d in dishes
        if d["restaurant_id"] not in restaurant_ids
    ]

    if invalid_dishes:
        raise ValueError(
            f"Dishes reference unknown restaurants: {invalid_dishes[:10]}"
        )

    with SessionLocal.begin() as db:
        # Restaurants must be inserted before dishes.
        upsert_records(db, Restaurant, restaurants)
        print(f"Processed {len(restaurants)} restaurants.")

        upsert_records(db, Dish, dishes)
        print(f"Processed {len(dishes)} dishes.")

        restaurant_count = db.scalar(
            select(func.count()).select_from(Restaurant)
        )

        dish_count = db.scalar(
            select(func.count()).select_from(Dish)
        )

        print("\nDatabase verification:")
        print("Restaurants:", restaurant_count)
        print("Dishes:", dish_count)

        if restaurant_count != 120 or dish_count != 3000:
            raise ValueError(
                "Unexpected record counts. Check the dataset and database."
            )

    print("\nDataset ingestion completed successfully!")


if __name__ == "__main__":
    seed_database()
