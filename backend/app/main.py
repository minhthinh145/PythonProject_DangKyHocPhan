from pathlib import Path
import logging
import asyncpg
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

# Rate limit (tùy chọn, giống express-rate-limit)
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware

from app.core.config import settings
from app.presentation.routes.lop_hoc_phan import router as lop_hoc_phan_router
from app.presentation.routes.auth import router as auth_router

logger = logging.getLogger("uvicorn")

# Limiter: 100 req / 15 minutes cho các route /api/**
limiter = Limiter(key_func=get_remote_address, default_limits=["100/15minute"])

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: initialize database pool
    app.state.dbpool = await asyncpg.create_pool(
        dsn=settings.POSTGRES_DSN, 
        min_size=1, 
        max_size=10
    )
    
    # Test database connection
    try:
        async with app.state.dbpool.acquire() as conn:
            await conn.execute("SELECT 1;")
            logger.info("✅ Connected to PostgreSQL database")
    except Exception as e:
        logger.exception("❌ Error connecting to database: %s", e)
        raise
    
    yield  # FastAPI runs...
    
    # Shutdown: close database pool
    pool = getattr(app.state, "dbpool", None)
    if pool:
        await pool.close()
        logger.info("✅ Closed database connection pool")

# Initialize FastAPI with lifespan
app = FastAPI(
    title=settings.APP_NAME,
    lifespan=lifespan
)

# Add rate limiter
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
app.add_middleware(SlowAPIMiddleware)

# CORS configuration
origins = [o.strip() for o in settings.CORS_ORIGINS.split(",") if o.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins or ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Static /uploads (dùng lại uploads Node)
uploads_dir = Path(settings.UPLOADS_DIR).resolve()
uploads_dir.mkdir(parents=True, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=str(uploads_dir)), name="uploads")

# Include routers (giữ prefix /api để FE không phải đổi)
app.include_router(auth_router, prefix="/api")
app.include_router(lop_hoc_phan_router, prefix="/api")
@app.get("/")
async def root():
    return {"app": settings.APP_NAME, "status": "ok"}