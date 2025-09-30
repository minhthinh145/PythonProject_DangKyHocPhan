# app/infrastructure/database/connection.py
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from contextlib import asynccontextmanager
from typing import AsyncGenerator
import logging

from app.core.config import settings

logger = logging.getLogger(__name__)

# Tạo async engine
engine = create_async_engine(
    settings.POSTGRES_DSN.replace("postgresql://", "postgresql+asyncpg://"),
    echo=False,
    future=True,
    pool_pre_ping=True,
    pool_size=10,
    max_overflow=20
)

# Tạo async session factory
async_session_factory = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False
)

async def get_session() -> AsyncGenerator[AsyncSession, None]:
    """FastAPI dependency để lấy database session"""
    async with async_session_factory() as session:
        try:
            yield session
        except Exception:
            await session.rollback()
            raise

# Database connection manager cho FastAPI lifespan
async def init_db():
    """Khởi tạo kết nối đến DB"""
    try:
        async with engine.begin() as conn:
            await conn.execute("SELECT 1")
        logger.info("✅ Database connection established successfully")
    except Exception as e:
        logger.error(f"❌ Error connecting to database: {e}")
        raise

async def close_db():
    """Đóng kết nối DB"""
    await engine.dispose()
    logger.info("✅ Database connection closed")