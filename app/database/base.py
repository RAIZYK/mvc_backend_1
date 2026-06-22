"""
Database configuration and session management.
Ready for microservice extraction — each service gets its own engine.
"""
from sqlalchemy import create_engine, event
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from typing import Generator

DATABASE_URL = "sqlite:///./app.db"  # Swap to PostgreSQL per microservice

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False},  # SQLite only
)


@event.listens_for(engine, "connect")
def _register_unicode_lower(dbapi_connection, connection_record):
    """
    SQLite's built-in lower()/LIKE only case-folds ASCII, so поиск по кириллице
    (например "робот" не находил "Робот") работал бы некорректно. Подменяем
    SQL-функцию lower() на Unicode-aware версию через str.lower() —
    после этого .ilike() в SQLAlchemy (lower(x) LIKE lower(y)) работает и для
    кириллицы.
    """
    dbapi_connection.create_function("lower", 1, lambda s: s.lower() if s is not None else s)


SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


def get_db() -> Generator:
    """Dependency injection для FastAPI — даёт сессию и закрывает её."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
