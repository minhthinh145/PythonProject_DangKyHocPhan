from fastapi import APIRouter, Depends, HTTPException, Query
from typing import Optional, List, Dict, Any
import asyncpg

from app.api.deps import get_db_pool, get_current_user, authorize

# Router 1: /api/thoi-khoa-bieu
router_tkb = APIRouter(prefix="/thoi-khoa-bieu", tags=["thoi-khoa-bieu"])

@router_tkb.get("", dependencies=[Depends(authorize(["sinh_vien"]))])
async def get_thoi_khoa_bieu(
    hocKy: Optional[str] = Query(None),
    namHoc: Optional[str] = Query(None),
    pool: asyncpg.Pool = Depends(get_db_pool),
    user=Depends(get_current_user),
) -> List[Dict[str, Any]]:
    """
    Trả về danh sách buổi học (KHÔNG gom theo ngày) của SV đã đăng ký, có thể lọc theo học kỳ & niên khóa.
    """
    try:
        q = """
            SELECT
              lhp.ma_lop,
              lhp.phong_hoc,
              lhp.ngay_hoc,
              lhp.tiet_bat_dau,
              lhp.tiet_ket_thuc,
              lhp.gio_hoc,
              lhp.ngay_bat_dau AS ngay_bat_dau_lhp,
              lhp.ngay_ket_thuc AS ngay_ket_thuc_lhp,
              lhp.tong_so_tiet,
              lhp.so_tiet_moi_buoi,
              hp.ten_hoc_phan,
              mh.ma_mon,
              mh.ten_mon,
              mh.so_tin_chi,
              u.ho_ten AS ten_giang_vien,
              k.ten_khoa,
              hk.ma_hoc_ky,
              nk.ten_nien_khoa,
              nk.ngay_bat_dau AS ngay_bat_dau_nien_khoa,
              nk.ngay_ket_thuc AS ngay_ket_thuc_nien_khoa
            FROM dang_ky_hoc_phan dkhp
            JOIN lop_hoc_phan lhp ON dkhp.lop_hoc_phan_id = lhp.id
            JOIN hoc_phan hp      ON lhp.hoc_phan_id = hp.id
            JOIN mon_hoc mh       ON hp.mon_hoc_id = mh.id
            LEFT JOIN giang_vien gv ON lhp.giang_vien_id = gv.id
            LEFT JOIN users u       ON gv.id = u.id
            LEFT JOIN khoa k        ON mh.khoa_id = k.id
            JOIN hoc_ky hk       ON hp.id_hoc_ky = hk.id
            JOIN nien_khoa nk    ON hk.id_nien_khoa = nk.id
            WHERE dkhp.sinh_vien_id = $1
              AND dkhp.trang_thai   = 'da_dang_ky'
        """
        params = [user["id"]]
        i = 1

        if hocKy:
            i += 1
            q += f" AND hk.ma_hoc_ky = ${i}"
            params.append(hocKy)

        if namHoc:
            i += 1
            q += f" AND nk.ten_nien_khoa = ${i}"
            params.append(namHoc)

        q += " ORDER BY lhp.ngay_hoc, lhp.tiet_bat_dau"

        async with pool.acquire() as conn:
            rows = await conn.fetch(q, *params)
        return [dict(r) for r in rows]
    except Exception:
        raise HTTPException(status_code=500, detail="Internal server error")


# Router 2: /api/lich-su-dang-ky
router_ls = APIRouter(prefix="/lich-su-dang-ky", tags=["lich-su-dang-ky"])

@router_ls.get("", dependencies=[Depends(authorize(["sinh_vien"]))])
async def get_lich_su_dang_ky(
    namHoc: Optional[str] = Query(None),
    hocKy: Optional[str] = Query(None),
    pool: asyncpg.Pool = Depends(get_db_pool),
    user=Depends(get_current_user),
):
    """
    Trả về lịch sử đăng ký của SV (da_dang_ky / da_huy) — có lọc theo niên khóa & học kỳ.
    """
    try:
        q = """
            SELECT
              dkhp.id,
              dkhp.trang_thai,
              dkhp.ngay_dang_ky,
              lhp.ma_lop,
              mh.ma_mon,
              mh.ten_mon,
              mh.so_tin_chi,
              sv.ma_so_sinh_vien
            FROM dang_ky_hoc_phan dkhp
            JOIN lop_hoc_phan lhp ON dkhp.lop_hoc_phan_id = lhp.id
            JOIN hoc_phan hp ON lhp.hoc_phan_id = hp.id
            JOIN mon_hoc mh ON hp.mon_hoc_id = mh.id
            JOIN sinh_vien sv ON dkhp.sinh_vien_id = sv.id
            JOIN hoc_ky hk ON hp.id_hoc_ky = hk.id
            JOIN nien_khoa nk ON hk.id_nien_khoa = nk.id
            WHERE dkhp.sinh_vien_id = $1
        """
        params = [user["id"]]
        i = 2

        if namHoc:
            q += f" AND nk.ten_nien_khoa = ${i}"
            params.append(namHoc)
            i += 1
        if hocKy:
            q += f" AND hk.ma_hoc_ky = ${i}"
            params.append(hocKy)

        q += " ORDER BY dkhp.ngay_dang_ky DESC"

        async with pool.acquire() as conn:
            rows = await conn.fetch(q, *params)

        data = []
        for r in rows:
            d = dict(r)
            d["trang_thai_text"] = "Đã đăng ký" if d.get("trang_thai") == "da_dang_ky" else "Đã hủy"
            data.append(d)

        return {"success": True, "data": data}
    except Exception:
        raise HTTPException(status_code=500, detail="Internal server error")
