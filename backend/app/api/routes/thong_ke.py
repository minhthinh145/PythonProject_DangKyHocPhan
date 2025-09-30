from fastapi import APIRouter, Depends, HTTPException, Query
from typing import Optional, List, Dict, Any
import asyncpg

from app.api.deps import get_db_pool, get_current_user  # get_current_user để bắt buộc đã đăng nhập

router = APIRouter(tags=["thong-ke"])


# ---------------------------------------------------------
# GET /api/thong-ke-lop-hoc-phan  (yêu cầu đăng nhập)
# Tham số: hkId (ưu tiên) hoặc hocKy + nienKhoa
# ---------------------------------------------------------
@router.get("/thong-ke-lop-hoc-phan")
async def thong_ke_lop_hoc_phan(
    hkId: Optional[str] = Query(None),
    hocKy: Optional[str] = Query(None, description="Ví dụ: 1 hoặc HK1"),
    nienKhoa: Optional[str] = Query(None, description="Ví dụ: 2025-2026"),
    pool: asyncpg.Pool = Depends(get_db_pool),
    user=Depends(get_current_user),
) -> List[Dict[str, Any]]:
    where_parts = ["hp.trang_thai_mo = TRUE"]
    params: List[Any] = []

    if hkId:
        params.append(hkId)
        where_parts.append(f"h_k.id = ${len(params)}")
    else:
        if hocKy:
            # Node convert "1" -> "HK1"
            hk = hocKy if hocKy.upper().startswith("HK") else f"HK{hocKy}"
            params.append(hk)
            where_parts.append(f"h_k.ma_hoc_ky = ${len(params)}")
        if nienKhoa:
            params.append(nienKhoa)
            where_parts.append(f"n_k.ten_nien_khoa = ${len(params)}")

    sql = f"""
      SELECT
        lhp.id,
        lhp.ma_lop,
        n_k.ten_nien_khoa AS nien_khoa,
        h_k.ma_hoc_ky     AS hoc_ky,
        mh.ten_mon        AS ten_hoc_phan,
        u.ho_ten          AS ten_giang_vien,
        lhp.so_luong_toi_da,
        lhp.so_luong_hien_tai,
        lhp.phong_hoc,
        lhp.ngay_hoc,
        lhp.gio_hoc,
        lhp.ngay_bat_dau,
        lhp.ngay_ket_thuc,
        lhp.tong_so_tiet,
        COALESCE(k.ten_khoa, 'Chưa xác định') AS dia_diem
      FROM lop_hoc_phan lhp
      JOIN hoc_phan hp        ON lhp.hoc_phan_id  = hp.id
      LEFT JOIN hoc_ky h_k    ON hp.id_hoc_ky     = h_k.id
      LEFT JOIN nien_khoa n_k ON h_k.id_nien_khoa = n_k.id
      JOIN mon_hoc mh         ON hp.mon_hoc_id    = mh.id
      LEFT JOIN giang_vien gv ON lhp.giang_vien_id = gv.id
      LEFT JOIN users u       ON gv.id            = u.id
      LEFT JOIN khoa k        ON gv.khoa_id       = k.id
      {"WHERE " + " AND ".join(where_parts) if where_parts else ""}
      ORDER BY n_k.ten_nien_khoa DESC, h_k.ma_hoc_ky ASC, lhp.ma_lop ASC
    """

    try:
        async with pool.acquire() as conn:
            rows = await conn.fetch(sql, *params)
        return [dict(r) for r in rows]
    except Exception:
        raise HTTPException(status_code=500, detail="Lỗi máy chủ")


# ---------------------------------------------------------
# GET /api/lay-danh-sach-sinh-vien-lhp?lhpId=...  (yêu cầu đăng nhập)
# ---------------------------------------------------------
@router.get("/lay-danh-sach-sinh-vien-lhp")
async def danh_sach_sv_lhp(
    lhpId: str = Query(..., description="ID của lớp học phần"),
    pool: asyncpg.Pool = Depends(get_db_pool),
    user=Depends(get_current_user),
):
    sql = """
      SELECT sv.ma_so_sinh_vien, u.ho_ten, k.ten_khoa
      FROM dang_ky_hoc_phan dk
      JOIN sinh_vien sv ON dk.sinh_vien_id = sv.id
      JOIN users u     ON sv.id = u.id
      JOIN khoa k      ON sv.khoa_id = k.id
      WHERE dk.lop_hoc_phan_id = $1
        AND dk.trang_thai = 'da_dang_ky'
      ORDER BY u.ho_ten ASC
    """
    try:
        async with pool.acquire() as conn:
            rows = await conn.fetch(sql, lhpId)
        return {"total": len(rows), "data": [dict(r) for r in rows]}
    except Exception:
        raise HTTPException(status_code=500, detail="Lỗi máy chủ")


# ---------------------------------------------------------
# GET /api/chi-tiet-lop-hoc-phan/{id}  (public như Node)
# ---------------------------------------------------------
@router.get("/chi-tiet-lop-hoc-phan/{id}")
async def chi_tiet_lop_hoc_phan(
    id: str,
    pool: asyncpg.Pool = Depends(get_db_pool),
):
    try:
        async with pool.acquire() as conn:
            row = await conn.fetchrow("SELECT id, ma_lop FROM lop_hoc_phan WHERE id = $1", id)
        if not row:
            raise HTTPException(status_code=404, detail="Không tìm thấy lớp học phần")
        return dict(row)
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(status_code=500, detail="Lỗi server")


# ---------------------------------------------------------
# GET /api/hoc-phan-mo  (public)
# (Dùng join hoc_ky/nien_khoa để lấy text hoc_ky & nam_hoc)
# ---------------------------------------------------------
@router.get("/hoc-phan-mo")
async def hoc_phan_mo(
    pool: asyncpg.Pool = Depends(get_db_pool),
):
    sql = """
      SELECT hp.id,
             mh.ma_mon,
             mh.ten_mon,
             h_k.ma_hoc_ky      AS hoc_ky,
             n_k.ten_nien_khoa  AS nam_hoc
      FROM hoc_phan hp
      JOIN mon_hoc mh    ON hp.mon_hoc_id    = mh.id
      JOIN hoc_ky h_k    ON hp.id_hoc_ky     = h_k.id
      JOIN nien_khoa n_k ON h_k.id_nien_khoa = n_k.id
      WHERE hp.trang_thai_mo = TRUE
      ORDER BY n_k.ten_nien_khoa DESC, h_k.ma_hoc_ky ASC
    """
    try:
        async with pool.acquire() as conn:
            rows = await conn.fetch(sql)
        return [dict(r) for r in rows]
    except Exception:
        raise HTTPException(status_code=500, detail="Lỗi server")


# ---------------------------------------------------------
# GET /api/hoc-phan/{hoc_phan_id}/sinh-vien  (public)
# ---------------------------------------------------------
@router.get("/hoc-phan/{hoc_phan_id}/sinh-vien")
async def danh_sach_sv_ghi_danh_theo_hp(
    hoc_phan_id: str,
    pool: asyncpg.Pool = Depends(get_db_pool),
):
    sql = """
      SELECT sv.ma_so_sinh_vien, u.ho_ten, sv.lop, k.ten_khoa, sv.khoa_hoc
      FROM ghi_danh gd
      JOIN sinh_vien sv ON gd.sinh_vien_id = sv.id
      JOIN users u      ON sv.id = u.id
      JOIN khoa k       ON sv.khoa_id = k.id
      WHERE gd.hoc_phan_id = $1
        AND gd.trang_thai = 'da_ghi_danh'
    """
    try:
        async with pool.acquire() as conn:
            rows = await conn.fetch(sql, hoc_phan_id)
        return [dict(r) for r in rows]
    except Exception:
        raise HTTPException(status_code=500, detail="Lỗi server")
