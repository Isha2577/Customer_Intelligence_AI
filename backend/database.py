import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# Default to a local SQLite database if POSTGRES_URL isn't provided
# (To easily run locally without Docker for the first spin-up)
SQLALCHEMY_DATABASE_URL = os.getenv(
    "POSTGRES_URL",
    "sqlite:///./customer_intelligence.db"
)

# Use appropriate connect_args depending on DB type
connect_args = {}
if SQLALCHEMY_DATABASE_URL.startswith("sqlite"):
    connect_args = {"check_same_thread": False}

engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args=connect_args)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
