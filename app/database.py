from __future__ import annotations

import logging
import time
from typing import Iterator

from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import get_settings

logger = logging.getLogger(__name__)


class Base(DeclarativeBase):
    pass


def build_engine(url: str | None = None) -> Engine:
    settings = get_settings()
    final_url = url or settings.resolved_database_url()
    connect_args: dict = {}
    if final_url.startswith("sqlite"):
        connect_args["check_same_thread"] = False
    return create_engine(
        final_url,
        pool_pre_ping=True,
        pool_recycle=3600,
        future=True,
        connect_args=connect_args,
    )


engine: Engine = build_engine()
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)


def get_db() -> Iterator[Session]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db(target_engine: Engine | None = None, *, retries: int = 20, delay: float = 1.5) -> None:
    target = target_engine or engine
    last_error: Exception | None = None
    for attempt in range(1, retries + 1):
        try:
            with target.connect() as conn:
                conn.execute(text("SELECT 1"))
            Base.metadata.create_all(bind=target)
            logger.info("Database is ready and tables are ensured.")
            return
        except OperationalError as exc:
            last_error = exc
            logger.warning(
                "Database not ready (attempt %d/%d): %s", attempt, retries, exc
            )
            time.sleep(delay)
    raise RuntimeError(
        f"Database connection failed after {retries} attempts: {last_error}"
    )
