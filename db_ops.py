from sqlalchemy import create_engine
from dotenv import load_dotenv
import os
from sqlalchemy.orm import sessionmaker

load_dotenv()

DB_HOST = os.getenv("Server")
DB_USER = os.getenv("login")
DB_PASSWORD = os.getenv("Haslo")
DB_NAME = os.getenv("Baza")

DB_URL = (
    f"postgresql+psycopg2://:{DB_USER}:{DB_PASSWORD}"
    f"@{DB_HOST}/{DB_NAME}"
)

engine = create_engine(
    DB_URL,
    echo = True,
    pool_pre_ping=True,
)

SessionLocal = sessionmaker(
    bind = engine,
    future = True
)

