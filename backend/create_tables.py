from app.core.database import Base, engine
import app.models

def create_tables():
    Base.metadata.create_all(bind=engine)
    print("Database tables created successfully!")

    print("Created tables:")
    for table_name in Base.metadata.tables.keys():
        print(f"- {table_name}")

if __name__ == "__main__":
    create_tables()