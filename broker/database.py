import os

from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from pathlib import Path

load_dotenv(Path(__file__).resolve().parent / ".env")

engine = None
SessionLocal = None


def get_session_factory():

    global engine, SessionLocal

    if SessionLocal is None:

        database_url = os.getenv("DATABASE_URL")

        if not database_url:
            raise RuntimeError(
                "DATABASE_URL is missing from environment variables."
            )

        if database_url.startswith("postgres://"):
            database_url = database_url.replace(
                "postgres://",
                "postgresql+psycopg2://",
                1
            )

        elif database_url.startswith("postgresql://"):
            database_url = database_url.replace(
                "postgresql://",
                "postgresql+psycopg2://",
                1
            )

        if database_url.startswith("sqlite"):

            engine = create_engine(
                database_url,
                connect_args={"check_same_thread": False}
            )

        else:

            engine = create_engine(
                database_url,
                pool_pre_ping=True,
                pool_recycle=300
        )

        SessionLocal = sessionmaker(
            autocommit=False,
            autoflush=False,
            bind=engine
        )

    return SessionLocal


def get_db():

    session_factory = get_session_factory()
    db = session_factory()

    try:
        yield db

    finally:
        db.close()

def initialize_database():

    from .models import Base

    session_factory = get_session_factory()
    database_engine = session_factory.kw["bind"]

    Base.metadata.create_all(bind=database_engine)