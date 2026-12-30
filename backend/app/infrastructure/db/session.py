"""OpenNotebook — Async database engine and session factory.

Provides:
- ``async_engine``: SQLAlchemy async engine instance
- ``AsyncSessionLocal``: session factory for creating async sessions
- ``get_db()``: FastAPI dependency that yields an ``AsyncSession``
"""

from __future__ import annotations

from collections.abc import AsyncGenerator
from typing import Any

from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.core.config import get_settings

settings = get_settings()

connect_args = {}
pool_kwargs: dict[str, Any] = {
    "pool_pre_ping": True,
    "pool_size": 10,
    "max_overflow": 20,
    "pool_recycle": 300,
}

if "pooler.supabase.com" in settings.database_url or "supabase" in settings.database_url or "6543" in settings.database_url:
    connect_args["statement_cache_size"] = 0
    pool_kwargs = {
        "pool_pre_ping": True,
        "pool_size": 10,
        "max_overflow": 20,
        "pool_recycle": 300,
    }

async_engine = create_async_engine(
    settings.database_url,
    echo=settings.debug,
    hide_parameters=True,
    connect_args=connect_args,
    **pool_kwargs,
)

AsyncSessionLocal = async_sessionmaker(
    bind=async_engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """Yield an async database session, ensuring cleanup on exit.

    Usage as a FastAPI dependency::

        @router.get("/items")
        async def list_items(db: AsyncSession = Depends(get_db)):
            ...
    """
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
