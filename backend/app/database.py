from __future__ import annotations

import os
from collections.abc import Generator
from pathlib import Path
from urllib.parse import unquote

from sqlalchemy import create_engine
from sqlalchemy import text
from sqlalchemy.orm import Session, declarative_base, sessionmaker


DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./data/clinical_trials.db")

_sqlite_path = None
if DATABASE_URL.startswith("sqlite"):
    database_path = unquote(DATABASE_URL.removeprefix("sqlite:///"))
    if database_path and database_path != ":memory:":
        _sqlite_path = Path(database_path)
        _sqlite_path.parent.mkdir(parents=True, exist_ok=True)

connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, connect_args=connect_args)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def create_tables() -> None:
    import app.models  # noqa: F401

    Base.metadata.create_all(bind=engine)
    _ensure_saved_case_filters_column()


def _ensure_saved_case_filters_column() -> None:
    if not DATABASE_URL.startswith("sqlite"):
        return

    with engine.begin() as connection:
        columns = connection.execute(text("PRAGMA table_info(saved_cases)")).fetchall()
        column_names = {column[1] for column in columns}
        if "filters" not in column_names:
            connection.execute(
                text("ALTER TABLE saved_cases ADD COLUMN filters JSON NOT NULL DEFAULT '{}'")
            )


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def check_database() -> None:
    with engine.connect() as connection:
        connection.execute(text("SELECT 1"))
