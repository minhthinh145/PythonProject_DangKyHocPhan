from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from typing import List
import asyncpg

from app.api.deps import get_db_pool, get_current_user, authorize

router = APIRouter(prefix="/ghi-danh", tags=["ghi-danh"])


# =============================================
# GET /api/ghi-danh/my   (SV xem các ghi danh của mình)
# =============================================
@router.get("/my", dependencies=[Depends(authorize(["sinh_vien"]))])
async def get_my_ghi_danh(
    pool: asyncpg.Pool = Depends(get_db_pool),
    user=Depends(get_current_user),
):
    try:
        q = """
            SELECT gd.*, gd.hoc_phan_id,
                   hp.ten_hoc_phan,
                   mh.ma_mon, mh.ten_mon, mh.so_tin_chi,
                   k.ten_khoa,
                   u.ho_ten AS ten_giang_vien
            FROM ghi_danh gd
            JOIN hoc_phan hp ON gd.hoc_phan_id = hp.id
            JOIN mon_hoc mh ON hp.mon_hoc_id = mh.id
            JOIN khoa k ON mh.khoa_id = k.id
            LEFT JOIN de_xuat_hoc_phan dx ON dx.mon_hoc_id = mh.id
            LEFT JOIN giang_vien gv ON dx.giang_vien_id = gv.id
            LEFT JOIN users u ON gv.id = u.id
            WHERE gd.sinh_vien_id = $1 AND gd.trang_thai = 'da_ghi_danh'
            ORDER BY k.ten_khoa, mh.ten_mon
        """
        async with pool.acquire() as conn:
            rows = await conn.fetch(q, user["id"])
        return [dict(r) for r in rows]
    except Exception:
        raise HTTPException(status_code=500, detail="Internal server error")


# =============================================
# POST /api/ghi-danh      (SV ghi danh nhiều học phần)
# =============================================
class GhiDanhInput(BaseModel):
    hocPhanIds: List[str]

@router.post("", dependencies=[Depends(authorize(["sinh_vien"]))])
async def create_ghi_danh(
    payload: GhiDanhInput,
    pool: asyncpg.Pool = Depends(get_db_pool),
    user=Depends(get_current_user),
):
    try:
        # 1) Kiểm tra phase
        async with pool.acquire() as conn:
            phase_row = await conn.fetchrow(
                "SELECT trang_thai_phase FROM he_thong ORDER BY created_at DESC LIMIT 1"
            )
            current_phase = phase_row["trang_thai_phase"] if phase_row else 1
            if current_phase != 2:
                raise HTTPException(status_code=400, detail="Ghi danh is not available in current phase")

            if not payload.hocPhanIds or not isinstance(payload.hocPhanIds, list):
                raise HTTPException(status_code=400, detail="Hoc phan IDs required")

            tr = conn.transaction()
            await tr.start()
            try:
                results = []
                for hoc_phan_id in payload.hocPhanIds:
                    # Đã tồn tại?
                    exist_q = "SELECT id FROM ghi_danh WHERE sinh_vien_id = $1 AND hoc_phan_id = $2"
                    exist = await conn.fetchrow(exist_q, user["id"], hoc_phan_id)

                    if exist:
                        update_q = """
                            UPDATE ghi_danh
                            SET trang_thai = 'da_ghi_danh', ngay_ghi_danh = CURRENT_TIMESTAMP
                            WHERE sinh_vien_id = $1 AND hoc_phan_id = $2
                            RETURNING *
                        """
                        row = await conn.fetchrow(update_q, user["id"], hoc_phan_id)
                        results.append(dict(row))
                    else:
                        # Giữ hành vi Node: INSERT đơn giản; nếu DB bạn không có default,
                        # bạn có thể đổi thành INSERT ... (sinh_vien_id, hoc_phan_id, trang_thai) VALUES (..., ..., 'da_ghi_danh')
                        insert_q = """
                            INSERT INTO ghi_danh (sinh_vien_id, hoc_phan_id)
                            VALUES ($1, $2)
                            RETURNING *
                        """
                        row = await conn.fetchrow(insert_q, user["id"], hoc_phan_id)
                        results.append(dict(row))

                await tr.commit()
                return {"message": "Ghi danh successful", "ghiDanh": results}
            except Exception:
                await tr.rollback()
                raise
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(status_code=500, detail="Internal server error")


# =============================================
# DELETE /api/ghi-danh/{hocPhanId}   (SV huỷ ghi danh)
# =============================================
@router.delete("/{hocPhanId}", dependencies=[Depends(authorize(["sinh_vien"]))])
async def cancel_ghi_danh(
    hocPhanId: str,
    pool: asyncpg.Pool = Depends(get_db_pool),
    user=Depends(get_current_user),
):
    try:
        # 1) Kiểm tra phase
        async with pool.acquire() as conn:
            phase_row = await conn.fetchrow(
                "SELECT trang_thai_phase FROM he_thong ORDER BY created_at DESC LIMIT 1"
            )
            current_phase = phase_row["trang_thai_phase"] if phase_row else 1
            if current_phase != 2:
                raise HTTPException(status_code=400, detail="Cannot cancel ghi danh in current phase")

            # 2) Huỷ
            q = """
                UPDATE ghi_danh
                SET trang_thai = 'da_huy'
                WHERE sinh_vien_id = $1 AND hoc_phan_id = $2
                RETURNING *
            """
            row = await conn.fetchrow(q, user["id"], hocPhanId)
            if not row:
                raise HTTPException(status_code=404, detail="Ghi danh not found")

            return {"message": "Ghi danh cancelled successfully", "ghiDanh": dict(row)}
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(status_code=500, detail="Internal server error")
