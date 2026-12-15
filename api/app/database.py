"""
Database Engine & Async Session Management for Prohori AI
Supports PostgreSQL in production and automatic SQLite fallback in local dev/test mode.
"""

import logging
import os
from collections.abc import AsyncGenerator
from pathlib import Path
from typing import Any

from sqlalchemy import event, text
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy.pool import NullPool, StaticPool

from .config import settings

logger = logging.getLogger("prohori.db")


def redact_database_url(raw_url: str) -> str:
    """Mask database credentials in connection strings before logging."""
    try:
        return make_url(raw_url).render_as_string(hide_password=True)
    except Exception:
        return "<database-url>"


class Base(DeclarativeBase):
    """Typed SQLAlchemy 2.0 declarative base."""


def _build_engine(db_url: str) -> AsyncEngine:
    if db_url.startswith("sqlite"):
        is_memory = ":memory:" in db_url
        kwargs: dict[str, Any] = {
            "echo": False,
            "future": True,
            "connect_args": {"timeout": 30, "check_same_thread": False},
            "poolclass": StaticPool if is_memory else NullPool,
        }
        eng = create_async_engine(db_url, **kwargs)
        wal_configured = False

        @event.listens_for(eng.sync_engine, "connect")
        def _set_sqlite_pragmas(dbapi_conn: Any, _conn_record: Any) -> None:
            nonlocal wal_configured
            cursor = dbapi_conn.cursor()
            try:
                cursor.execute("PRAGMA busy_timeout=30000")
                if not is_memory and not wal_configured:
                    cursor.execute("PRAGMA journal_mode=WAL")
                    cursor.execute("PRAGMA synchronous=NORMAL")
                    wal_configured = True
            finally:
                cursor.close()

        return eng

    return create_async_engine(
        db_url,
        echo=False,
        future=True,
        pool_pre_ping=True,
    )


# Configure async engine
engine = _build_engine(settings.async_database_url)

AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False
)


async def _ensure_schema_columns(conn: Any) -> None:
    """Apply lightweight additive column migrations for existing local SQLite/Postgres databases."""
    dialect = conn.dialect.name
    for col_name, col_type in (("prev_hash", "VARCHAR(64)"), ("entry_hash", "VARCHAR(64)")):
        try:
            await conn.execute(text(f"SELECT {col_name} FROM audit_logs LIMIT 1"))
        except Exception:
            if dialect == "postgresql":
                await conn.execute(text(f"ALTER TABLE audit_logs ADD COLUMN IF NOT EXISTS {col_name} {col_type}"))
            else:
                await conn.execute(text(f"ALTER TABLE audit_logs ADD COLUMN {col_name} {col_type}"))


async def init_db() -> None:
    """Initialize database schemas and tables with automatic SQLite fallback."""
    global engine, AsyncSessionLocal
    try:
        async with engine.begin() as conn:
            # Create tables
            await conn.run_sync(Base.metadata.create_all)
            await _ensure_schema_columns(conn)
            logger.info("Database schema initialized successfully.")
    except Exception as e:
        err_msg = str(e).lower()
        if "connection" in err_msg or "refused" in err_msg or "connect" in err_msg:
            data_dir = Path(os.getenv("PROHORI_DATA_DIR", "data"))
            data_dir.mkdir(parents=True, exist_ok=True)
            fallback_db_path = (data_dir / "prohori.db").as_posix()
            fallback_url = f"sqlite+aiosqlite:///{fallback_db_path}"
            safe_url = redact_database_url(settings.DATABASE_URL)
            logger.warning(f"PostgreSQL unreachable at {safe_url}. Falling back gracefully to local SQLite: {fallback_url}")
            engine = _build_engine(fallback_url)
            AsyncSessionLocal = async_sessionmaker(
                bind=engine,
                class_=AsyncSession,
                expire_on_commit=False,
                autoflush=False
            )
            async with engine.begin() as conn:
                await conn.run_sync(Base.metadata.create_all)
                await _ensure_schema_columns(conn)
            logger.info(f"SQLite database initialized successfully at {fallback_db_path}.")
        else:
            logger.error(f"Error initializing database: {e}")
            raise e



async def check_db_health() -> bool:
    """Check database connectivity."""
    try:
        async with engine.connect() as conn:
            await conn.execute(text("SELECT 1"))
            return True
    except Exception as e:
        logger.warning(f"Database health check failed: {e}")
        return False


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """FastAPI dependency for obtaining async database session."""
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()

