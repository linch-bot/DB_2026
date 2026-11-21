import os
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

load_dotenv()

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+psycopg2://techstore_user:techstore_pass@db:5432/techstore",
)


class Base(DeclarativeBase):
    pass


engine = create_engine(DATABASE_URL, echo=False, future=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)


def create_session_factory(database_url: str):
    custom_engine = create_engine(database_url, echo=False, future=True)
    return custom_engine, sessionmaker(
        bind=custom_engine,
        autoflush=False,
        autocommit=False,
        expire_on_commit=False,
    )