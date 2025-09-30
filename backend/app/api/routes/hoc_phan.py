from fastapi import APIRouter, Depends, HTTPException, Query
from typing import Optional
import asyncpg

from app.api.deps import get_db_pool, get_current_user, authorize

router = APIRouter(prefix="/hoc-phan", tags=["hoc-phan"])


# ============================================================
# GET /api/hoc-phan  (approved only, lọc theo hocKy/namHoc/khoaId) — KHỚP NODE
# ============================================================
@router.get("")
async def list_hoc_phan(
    hocKy: Optional[str] = Query(None),
    namHoc: Optional[str] = Query(None),
    khoaId: Optional[str] = Query(None),
    pool: asyncpg.Pool = Depends(get_db_pool),
    user=Depends(get_current_user),
):
    try:
        q = """
            SELECT hp.*, mh.ma_mon, mh.ten_mon, mh.so_tin_chi, k.ten_khoa
            FROM hoc_phan hp
            JOIN mon_hoc mh ON hp.mon_hoc_id = mh.id
            JOIN khoa k ON mh.khoa_id = k.id
            WHERE hp.trang_thai_mo = TRUE
        """
        params = []
        i = 0

        if hocKy:
            i += 1
            q += f" AND hp.hoc_ky = ${i}"
            params.append(hocKy)

        if namHoc:
            i += 1
            q += f" AND hp.nam_hoc = ${i}"
            params.append(namHoc)

        if khoaId:
            i += 1
            q += f" AND mh.khoa_id = ${i}"
            params.append(khoaId)

        q += " ORDER BY k.ten_khoa, mh.ten_mon"

        async with pool.acquire() as conn:
            rows = await conn.fetch(q, *params)

        return [dict(r) for r in rows]
    except Exception:
        # Nếu DB bạn KHÔNG có cột hp.hoc_ky / hp.nam_hoc (chỉ có id_hoc_ky),
        # hãy báo mình để mình đổi filter sang join qua hoc_ky/nien_khoa giống route dưới.
        raise HTTPException(status_code=500, detail="Internal server error")


# ============================================================
# GET /api/hoc-phan/co-the-ghi-danh  (SV) — KHỚP NODE
# ============================================================
@router.get("/co-the-ghi-danh", dependencies=[Depends(authorize(["sinh_vien"]))])
async def hoc_phan_co_the_ghi_danh(
    pool: asyncpg.Pool = Depends(get_db_pool),
    user=Depends(get_current_user),
):
    try:
        async with pool.acquire() as conn:
            # 1) Phase hiện tại
            phase_row = await conn.fetchrow(
                "SELECT trang_thai_phase FROM he_thong ORDER BY created_at DESC LIMIT 1"
            )
            current_phase = phase_row["trang_thai_phase"] if phase_row else 1
            if current_phase != 2:
                raise HTTPException(status_code=400, detail="Chưa đến giai đoạn ghi danh")

            # 2) Lấy học kỳ & niên khóa hiện tại
            state_q = """
                SELECT hk.ma_hoc_ky AS hoc_ky_hien_tai, nk.ten_nien_khoa AS nien_khoa_hien_tai
                FROM hoc_ky hk
                JOIN nien_khoa nk ON hk.id_nien_khoa = nk.id
                WHERE hk.trang_thai_hien_tai = TRUE
            """
            state = await conn.fetchrow(state_q)
            if not state:
                raise HTTPException(status_code=400, detail="Không thể xác định học kỳ và niên khóa hiện tại")

            # 3) Danh sách học phần có thể ghi danh
            q = """
                SELECT
                  hp.id,
                  mh.ma_mon,
                  mh.ten_mon,
                  mh.so_tin_chi,
                  mh.loai_mon,
                  k.ten_khoa,
                  u.ho_ten AS ten_giang_vien,
                  CASE WHEN gd.id IS NOT NULL THEN TRUE ELSE FALSE END AS da_ghi_danh
                FROM hoc_phan hp
                JOIN mon_hoc mh ON hp.mon_hoc_id = mh.id
                JOIN khoa k ON mh.khoa_id = k.id
                LEFT JOIN de_xuat_hoc_phan dx ON dx.mon_hoc_id = mh.id
                LEFT JOIN giang_vien gv ON dx.giang_vien_id = gv.id
                LEFT JOIN users u ON gv.id = u.id
                JOIN hoc_ky h_k ON hp.id_hoc_ky = h_k.id
                JOIN nien_khoa n_k ON h_k.id_nien_khoa = n_k.id
                LEFT JOIN ghi_danh gd
                    ON gd.hoc_phan_id = hp.id
                   AND gd.sinh_vien_id = $3
                   AND gd.trang_thai = 'da_ghi_danh'
                WHERE
                  hp.trang_thai_mo = TRUE
                  AND h_k.ma_hoc_ky = $1
                  AND n_k.ten_nien_khoa = $2
                ORDER BY k.ten_khoa, mh.ten_mon
            """
            rows = await conn.fetch(
                q,
                state["hoc_ky_hien_tai"],
                state["nien_khoa_hien_tai"],
                user["id"],
            )

        return [dict(r) for r in rows]
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(status_code=500, detail="Internal server error")
