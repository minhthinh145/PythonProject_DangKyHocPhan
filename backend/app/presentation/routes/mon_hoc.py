from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel
from typing import Optional, List
from math import ceil
import asyncpg
from asyncpg.exceptions import UniqueViolationError
from fastapi import Query

from app.presentation.deps import get_db_pool, get_current_user, authorize

router = APIRouter(prefix="/mon-hoc", tags=["mon-hoc"])


# =========================
# GET /api/mon-hoc  (filters + pagination)
# =========================
@router.get("")
async def list_mon_hoc(
    khoaId: Optional[str] = None,
    loaiMon: Optional[str] = None,
    keyword: Optional[str] = None,
    page: int = Query(1, ge=1),
    limit: int = Query(50, ge=1, le=200),
    pool: asyncpg.Pool = Depends(get_db_pool),
    user=Depends(get_current_user),
):
    try:
        # Build main query
        query = """
            SELECT mh.*, k.ten_khoa
            FROM mon_hoc mh
            JOIN khoa k ON mh.khoa_id = k.id
            WHERE 1=1
        """
        params = []
        i = 0

        if khoaId:
            i += 1
            query += f" AND mh.khoa_id = ${i}"
            params.append(khoaId)

        if loaiMon:
            i += 1
            query += f" AND mh.loai_mon = ${i}"
            params.append(loaiMon)

        if keyword:
            i += 1
            query += f" AND (mh.ten_mon ILIKE ${i} OR mh.ma_mon ILIKE ${i})"
            params.append(f"%{keyword}%")

        query += " ORDER BY mh.thu_tu_hoc, mh.ten_mon"

        # pagination
        offset = (page - 1) * limit
        i += 1
        query += f" LIMIT ${i}"
        params.append(limit)
        i += 1
        query += f" OFFSET ${i}"
        params.append(offset)

        # run
        async with pool.acquire() as conn:
            rows = await conn.fetch(query, *params)

        # Count query (same filters, no limit/offset)
        count_q = """
            SELECT COUNT(*)
            FROM mon_hoc mh
            JOIN khoa k ON mh.khoa_id = k.id
            WHERE 1=1
        """
        count_params = []
        j = 0

        if khoaId:
            j += 1
            count_q += f" AND mh.khoa_id = ${j}"
            count_params.append(khoaId)

        if loaiMon:
            j += 1
            count_q += f" AND mh.loai_mon = ${j}"
            count_params.append(loaiMon)

        if keyword:
            j += 1
            count_q += f" AND (mh.ten_mon ILIKE ${j} OR mh.ma_mon ILIKE ${j})"
            count_params.append(f"%{keyword}%")

        async with pool.acquire() as conn:
            count_row = await conn.fetchrow(count_q, *count_params)

        total_items = int(count_row["count"]) if count_row and "count" in count_row else 0
        total_pages = (total_items + limit - 1) // limit

        return {
            "data": [dict(r) for r in rows],
            "pagination": {
                "page": page,
                "limit": limit,
                "totalItems": total_items,
                "totalPages": total_pages,
            },
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail="Internal server error")


# =========================
# GET /api/mon-hoc/{id}/prerequisites
# =========================
@router.get("/{id}/prerequisites")
async def get_prerequisites(
    id: str,
    pool: asyncpg.Pool = Depends(get_db_pool),
    user=Depends(get_current_user),
):
    try:
        query = """
            SELECT mtq.*, mh.ma_mon, mh.ten_mon, mh.so_tin_chi
            FROM mon_tien_quyet mtq
            JOIN mon_hoc mh ON mtq.mon_tien_quyet_id = mh.id
            WHERE mtq.mon_hoc_id = $1
            ORDER BY mh.thu_tu_hoc
        """
        async with pool.acquire() as conn:
            rows = await conn.fetch(query, id)
        return [dict(r) for r in rows]
    except Exception:
        raise HTTPException(status_code=500, detail="Internal server error")


# =========================
# POST /api/mon-hoc  (role: truong_khoa, tro_ly_khoa, phong_dao_tao)
# =========================
class Prereq(BaseModel):
    id: str
    batBuoc: Optional[bool] = True
    ghiChu: Optional[str] = None

class CreateMonHocInput(BaseModel):
    maMon: str
    tenMon: str
    soTinChi: int
    khoaId: str
    loaiMon: Optional[str] = "chuyen_nganh"
    moTa: Optional[str] = None
    laMonChung: Optional[bool] = False
    thuTuHoc: Optional[int] = 1
    prerequisites: Optional[List[Prereq]] = None

@router.post("", status_code=status.HTTP_201_CREATED,
             dependencies=[Depends(authorize(["truong_khoa", "tro_ly_khoa", "phong_dao_tao"]))])
async def create_mon_hoc(
    payload: CreateMonHocInput,
    pool: asyncpg.Pool = Depends(get_db_pool),
    user=Depends(get_current_user),
):
    # Check permission: non-PDT must belong to the same khoa
    if user.get("loai_tai_khoan") != "phong_dao_tao":
        role = user.get("loai_tai_khoan")
        # Whitelist tên bảng theo role để tránh injection
        table_by_role = {"truong_khoa": "truong_khoa", "tro_ly_khoa": "tro_ly_khoa"}
        table = table_by_role.get(role)
        if not table:
            raise HTTPException(status_code=403, detail="Insufficient permissions")

        # SELECT khoa_id FROM <role_table> WHERE id = $1
        query_khoa = f"SELECT khoa_id FROM {table} WHERE id = $1"
        async with pool.acquire() as conn:
            row = await conn.fetchrow(query_khoa, user["id"])
        if not row or str(row["khoa_id"]) != str(payload.khoaId):
            raise HTTPException(status_code=403, detail="Cannot create mon hoc for other khoa")

    async with pool.acquire() as conn:
        tr = conn.transaction()
        await tr.start()
        try:
            insert_q = """
                INSERT INTO mon_hoc
                    (ma_mon, ten_mon, so_tin_chi, khoa_id, loai_mon, mo_ta, la_mon_chung, thu_tu_hoc)
                VALUES ($1, $2, $3, $4, $5, $6, $7, $8)
                RETURNING *
            """
            row = await conn.fetchrow(
                insert_q,
                payload.maMon,
                payload.tenMon,
                payload.soTinChi,
                payload.khoaId,
                payload.loaiMon or "chuyen_nganh",
                payload.moTa,
                payload.laMonChung or False,
                payload.thuTuHoc or 1,
            )
            mon_hoc_id = row["id"]

            # Insert prerequisites nếu có
            if payload.prerequisites:
                for p in payload.prerequisites:
                    await conn.execute(
                        """
                        INSERT INTO mon_tien_quyet (mon_hoc_id, mon_tien_quyet_id, bat_buoc, ghi_chu)
                        VALUES ($1, $2, $3, $4)
                        """,
                        mon_hoc_id,
                        p.id,
                        True if p.batBuoc is None else p.batBuoc,
                        p.ghiChu,
                    )

            await tr.commit()
            return {"message": "Mon hoc created successfully", "monHoc": dict(row)}
        except UniqueViolationError:
            await tr.rollback()
            raise HTTPException(status_code=400, detail="Ma mon already exists")
        except Exception as e:
            await tr.rollback()
            raise HTTPException(status_code=500, detail="Internal server error")

# =========================
# GET /api/mon-hoc/search
# =========================
@router.get("/search")
async def search_mon_hoc(
    q: str = Query(..., description="Từ khóa tìm kiếm", min_length=1),
    pool: asyncpg.Pool = Depends(get_db_pool),
):
    """
    Tìm kiếm môn học theo mã môn hoặc tên môn (ILIKE), trả tối đa 50 kết quả.
    Public (không yêu cầu đăng nhập) — giống Node.
    """
    if not q.strip():
        raise HTTPException(status_code=400, detail="Thiếu từ khóa tìm kiếm")

    sql = """
        SELECT id, ma_mon, ten_mon, so_tin_chi, loai_mon
        FROM mon_hoc
        WHERE ma_mon ILIKE $1 OR ten_mon ILIKE $1
        ORDER BY ten_mon ASC
        LIMIT 50
    """
    try:
        async with pool.acquire() as conn:
            rows = await conn.fetch(sql, f"%{q}%")
        return [dict(r) for r in rows]
    except Exception:
        raise HTTPException(status_code=500, detail="Lỗi server")
