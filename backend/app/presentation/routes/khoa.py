from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
import asyncpg
from asyncpg.exceptions import UniqueViolationError

from app.presentation.deps import get_db_pool, get_current_user, authorize

router = APIRouter(prefix="/khoa", tags=["khoa"])


# =========================
# GET /api/khoa
# =========================
@router.get("")
async def get_all_khoa(
    pool: asyncpg.Pool = Depends(get_db_pool),
    user=Depends(get_current_user),
):
    try:
        query = """
            SELECT id, ma_khoa, ten_khoa, ngay_thanh_lap
            FROM khoa
            WHERE trang_thai_hoat_dong = true
            ORDER BY ten_khoa
        """
        async with pool.acquire() as conn:
            rows = await conn.fetch(query)
        return [dict(r) for r in rows]  # luôn trả về mảng
    except Exception:
        raise HTTPException(status_code=500, detail="Internal server error")


# =========================
# POST /api/khoa  (role: phong_dao_tao)
# =========================
class CreateKhoaInput(BaseModel):
    maKhoa: str
    tenKhoa: str
    # các trường dưới đây được Node đọc nhưng không insert
    moTa: str | None = None
    diaChi: str | None = None
    soDienThoai: str | None = None
    email: str | None = None

@router.post("", status_code=status.HTTP_201_CREATED)
async def create_khoa(
    payload: CreateKhoaInput,
    pool: asyncpg.Pool = Depends(get_db_pool),
    user=Depends(authorize(["phong_dao_tao"])),
):
    # Giữ đúng hành vi server.js: chỉ insert ma_khoa, ten_khoa, ngay_thanh_lap
    insert_sql = """
        INSERT INTO khoa (ma_khoa, ten_khoa, ngay_thanh_lap)
        VALUES ($1, $2, CURRENT_DATE)
        RETURNING *
    """
    try:
        async with pool.acquire() as conn:
            row = await conn.fetchrow(insert_sql, payload.maKhoa, payload.tenKhoa)

        return {
            "message": "Khoa created successfully",
            "khoa": dict(row) if row else None,
        }
    except UniqueViolationError:
        # 23505: unique_violation
        raise HTTPException(status_code=400, detail="Ma khoa already exists")
    except Exception as e:
        raise HTTPException(status_code=500, detail="Internal server error")


# =========================
# GET /api/khoa/{khoaId}/nganh
# =========================
@router.get("/{khoaId}/nganh")
async def get_nganh_by_khoa(
    khoaId: str,
    pool: asyncpg.Pool = Depends(get_db_pool),
    user=Depends(get_current_user),
):
    try:
        query = """
            SELECT * FROM nganh_hoc
            WHERE khoa_id = $1
            ORDER BY ten_nganh
        """
        async with pool.acquire() as conn:
            rows = await conn.fetch(query, khoaId)
        return [dict(r) for r in rows]
    except Exception:
        raise HTTPException(status_code=500, detail="Internal server error")
