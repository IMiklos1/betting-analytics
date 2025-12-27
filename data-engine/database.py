import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from dotenv import load_dotenv

# 1. Load the .env file from the parent directory
load_dotenv(dotenv_path="../.env")

# 2. Get the URL
DATABASE_URL = os.getenv("DATABASE_URL")

if not DATABASE_URL:
    raise ValueError("DATABASE_URL is not set in .env file")

# 3. Create the engine (the connection factory)
engine = create_engine(DATABASE_URL)

# 4. Create a SessionLocal class (we use this to create individual DB sessions)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Helper function to get a DB session
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()