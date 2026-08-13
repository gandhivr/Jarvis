"""Database session management."""

import logging
from collections.abc import AsyncGenerator

import aiosqlite
from sqlalchemy import event
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

from jarvis.core.config import get_settings
from jarvis.db.models import Base

logger = logging.getLogger("jarvis.db")

_engine = None
_session_factory: async_sessionmaker[AsyncSession] | None = None


def get_engine():
    global _engine
    if _engine is None:
        settings = get_settings()
        _engine = create_async_engine(
            settings.database_url,
            echo=settings.debug,
            # Reuse one async SQLite connection so local chat writes do not contend.
            poolclass=StaticPool,
            # SQLite will retry locked writes for up to 30 seconds.
            connect_args={"timeout": 30},
        )

        @event.listens_for(_engine.sync_engine, "connect")
        def _set_sqlite_pragmas(dbapi_connection, _connection_record):
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA journal_mode=WAL")
            cursor.execute("PRAGMA synchronous=NORMAL")
            cursor.execute("PRAGMA cache_size=-32000")
            cursor.execute("PRAGMA temp_store=MEMORY")
            cursor.execute("PRAGMA mmap_size=268435456")
            cursor.execute("PRAGMA busy_timeout=30000")
            cursor.close()
    return _engine


def get_session_factory() -> async_sessionmaker[AsyncSession]:
    global _session_factory
    if _session_factory is None:
        _session_factory = async_sessionmaker(
            get_engine(),
            class_=AsyncSession,
            expire_on_commit=False,
        )
    return _session_factory


async def _apply_pragmas(db_path: str) -> None:
    """Apply WAL and performance PRAGMAs directly via aiosqlite."""
    async with aiosqlite.connect(db_path) as db:
        await db.execute("PRAGMA journal_mode=WAL")
        await db.execute("PRAGMA synchronous=NORMAL")
        await db.execute("PRAGMA cache_size=-32000")   # 32 MB
        await db.execute("PRAGMA temp_store=MEMORY")
        await db.execute("PRAGMA mmap_size=268435456") # 256 MB
        await db.execute("PRAGMA busy_timeout=30000")  # 30s retry on lock
        await db.commit()
        result = await db.execute("PRAGMA journal_mode")
        row = await result.fetchone()
        logger.info("SQLite journal_mode: %s", row[0] if row else "unknown")


async def init_db() -> None:
    settings = get_settings()
    db_path = str(settings.data_dir / settings.db_filename)

    # Step 1: apply PRAGMAs directly — before SQLAlchemy touches the file
    await _apply_pragmas(db_path)

    # Step 2: create tables via SQLAlchemy
    engine = get_engine()
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    logger.info("Database initialized: %s", db_path)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    factory = get_session_factory()
    async with factory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()
