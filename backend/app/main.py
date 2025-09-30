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
from app.api.routes.health import router as health_router
from app.api.routes.momo import router_momo, router_payment
from app.api.routes.auth import router as auth_router
from app.api.routes.system import router_system, router_metadata, router_misc
from app.api.routes.khoa import router as khoa_router
from app.api.routes.mon_hoc import router as mon_hoc_router
from app.api.routes.de_xuat_hoc_phan import router as de_xuat_router
from app.api.routes.giang_vien import router as giang_vien_router
from app.api.routes.hoc_phan import router as hoc_phan_router
from app.api.routes.ghi_danh import router as ghi_danh_router
from app.api.routes.tao_lop_hoc_phan import router as tao_lop_router
from app.api.routes.dang_ky import router as dang_ky_router
from app.api.routes.thoi_khoa_bieu import router_tkb, router_ls
from app.api.routes.upload_excel import router as upload_excel_router
from app.api.routes.thong_ke import router as thong_ke_router
from app.api.routes.xoa_du_lieu import router as xoa_router
from app.api.routes.cap_nhat import router as cap_nhat_router
from app.api.routes.system import router as system_router
from app.api.routes.pdt_stats import router as router_pdt_stats
from app.api.routes.lop_hoc_phan import router as lop_hoc_phan_router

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
app.include_router(health_router,   prefix="/api")
app.include_router(router_momo,     prefix="/api")
app.include_router(router_payment,  prefix="/api")
app.include_router(auth_router, prefix="/api")
app.include_router(router_system,  prefix="/api")
app.include_router(router_metadata, prefix="/api")
app.include_router(router_misc,    prefix="/api")
app.include_router(khoa_router, prefix="/api")
app.include_router(mon_hoc_router, prefix="/api")
app.include_router(de_xuat_router, prefix="/api")
app.include_router(giang_vien_router, prefix="/api")
app.include_router(hoc_phan_router, prefix="/api")
app.include_router(ghi_danh_router, prefix="/api")
app.include_router(tao_lop_router, prefix="/api")
app.include_router(dang_ky_router, prefix="/api")
app.include_router(router_tkb, prefix="/api")
app.include_router(router_ls,  prefix="/api")
app.include_router(upload_excel_router, prefix="/api")
app.include_router(thong_ke_router, prefix="/api")
app.include_router(xoa_router, prefix="/api")
app.include_router(cap_nhat_router, prefix="/api")
app.include_router(system_router, prefix="/api")
app.include_router(router_pdt_stats, prefix="/api")
app.include_router(lop_hoc_phan_router, prefix="/api")

@app.get("/")
async def root():
    return {"app": settings.APP_NAME, "status": "ok"}