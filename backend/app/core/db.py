import asyncpg
from typing import Optional
from .config import settings

# Global pool instance
_pool: Optional[asyncpg.Pool] = None

async def get_pool() -> asyncpg.Pool:
    """
    Trả về database connection pool.
    Tạo pool nếu chưa tồn tại.
    """
    global _pool
    
    if _pool is None:
        _pool = await asyncpg.create_pool(
            settings.POSTGRES_DSN,
            min_size=1,
            max_size=10,
            command_timeout=60
        )
    
    return _pool

async def close_pool():
    """
    Đóng database connection pool.
    """
    global _pool
    if _pool:
        await _pool.close()
        _pool = None