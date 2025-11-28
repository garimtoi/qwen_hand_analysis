"""
Database Configuration for OTT Platform

PostgreSQL Async Session Management with SQLite Fallback
"""

import os
import logging
from typing import AsyncGenerator
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.pool import NullPool, StaticPool

from backend.models.ott_models import Base

logger = logging.getLogger(__name__)

# Database URL from environment
DATABASE_URL = os.getenv(
    'DATABASE_URL',
    'postgresql+asyncpg://pokervod:password@localhost:5432/pokervod'
)

# Check if using SQLite fallback (for development without PostgreSQL)
USE_SQLITE_FALLBACK = os.getenv('USE_SQLITE_FALLBACK', 'true').lower() == 'true'

# Convert postgresql:// to postgresql+asyncpg:// if needed
if DATABASE_URL.startswith('postgresql://'):
    DATABASE_URL = DATABASE_URL.replace('postgresql://', 'postgresql+asyncpg://', 1)

# Try PostgreSQL, fallback to SQLite for development
_use_sqlite = False

def _create_engine():
    global _use_sqlite

    if USE_SQLITE_FALLBACK:
        # Use SQLite for development
        sqlite_path = os.path.join(os.path.dirname(__file__), '..', '..', 'data', 'pokervod.db')
        os.makedirs(os.path.dirname(sqlite_path), exist_ok=True)
        sqlite_url = f"sqlite+aiosqlite:///{sqlite_path}"
        logger.info(f"[OTT] Using SQLite fallback: {sqlite_path}")
        _use_sqlite = True
        return create_async_engine(
            sqlite_url,
            echo=os.getenv('SQL_ECHO', 'false').lower() == 'true',
            poolclass=StaticPool,
            connect_args={"check_same_thread": False}
        )

    # Use PostgreSQL
    logger.info(f"[OTT] Using PostgreSQL: {DATABASE_URL.split('@')[-1] if '@' in DATABASE_URL else DATABASE_URL}")
    return create_async_engine(
        DATABASE_URL,
        echo=os.getenv('SQL_ECHO', 'false').lower() == 'true',
        poolclass=NullPool,  # Disable pooling for serverless
    )

# Create async engine
engine = _create_engine()

# Create async session factory
async_session_factory = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """
    Dependency for FastAPI routes

    Usage:
        @router.get("/items")
        async def get_items(db: AsyncSession = Depends(get_db)):
            ...
    """
    async with async_session_factory() as session:
        try:
            yield session
        finally:
            await session.close()


async def init_db():
    """
    Initialize database tables

    Call this on application startup
    """
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def close_db():
    """
    Close database connections

    Call this on application shutdown
    """
    await engine.dispose()
