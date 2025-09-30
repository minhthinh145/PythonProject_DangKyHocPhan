from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from typing import List, Optional
import asyncpg

from app.api.deps import get_db_pool, get_current_user, authorize

router = APIRouter(prefix="/pdt/tao-lop-hoc-phan", tags=["pdt-tao-lop-hoc-phan"])


# ================================
# 1) GET /api/pdt/tao-lop-hoc-phan/danh-sach?idHocKy=...
# ================================
@router.get("/danh-sach", dependencies=[Depends(authorize(["phong_dao_tao"]))])
async def ds_hoc_phan_ghi_danh(
    idHocKy: str = Query(..., description="ID học kỳ hiện tại"),
    pool: asyncpg.Pool = Depends(get_db_pool),
    user=Depends(get_current_user),
):
    try:
        q = """
            SELECT
                hp.id AS hoc_phan_id,
                mh.ma_mon, mh.ten_mon, mh.so_tin_chi,
                COUNT(gd.id) AS so_luong_sv,
                u.ho_ten AS ten_giang_vien,
                gv.id AS giang_vien_id,
                mh.khoa_id
            FROM hoc_phan hp
            JOIN mon_hoc mh ON hp.mon_hoc_id = mh.id
            LEFT JOIN ghi_danh gd
                ON gd.hoc_phan_id = hp.id
               AND gd.trang_thai = 'da_ghi_danh'
            LEFT JOIN de_xuat_hoc_phan dx
                ON dx.mon_hoc_id = mh.id
               AND dx.trang_thai = 'pdt_duyet'
            LEFT JOIN giang_vien gv ON dx.giang_vien_id = gv.id
            LEFT JOIN users u ON gv.id = u.id
            WHERE hp.trang_thai_mo = TRUE
              AND hp.id_hoc_ky = $1
            GROUP BY hp.id, mh.ma_mon, mh.ten_mon, mh.so_tin_chi, u.ho_ten, gv.id, mh.khoa_id
            ORDER BY mh.ten_mon
        """
        async with pool.acquire() as conn:
            rows = await conn.fetch(q, idHocKy)
        return [dict(r) for r in rows]
    except Exception:
        raise HTTPException(status_code=500, detail="Lỗi server")


# ================================
# 2) POST /api/pdt/tao-lop-hoc-phan
# ================================
class TaoLopItem(BaseModel):
    hocPhanId: str
    giangVienId: Optional[str] = None
    soLuongLop: int = Field(ge=1)
    tietBatDau: int = Field(ge=1, le=10)
    tietKetThuc: int = Field(ge=1, le=10)
    soTietMoiBuoi: Optional[int] = None
    tongSoTiet: Optional[int] = None
    ngayBatDau: Optional[str] = None   # YYYY-MM-DD (giữ đúng như Node)
    ngayKetThuc: Optional[str] = None  # YYYY-MM-DD
    ngayHoc: Optional[str] = None      # ví dụ "2,4,6" hoặc chuỗi tùy DB
    phongHoc: Optional[str] = None

class TaoLopInput(BaseModel):
    danhSachLop: List[TaoLopItem]

@router.post("", dependencies=[Depends(authorize(["phong_dao_tao"]))])
async def tao_lop_hoc_phan(
    payload: TaoLopInput,
    pool: asyncpg.Pool = Depends(get_db_pool),
    user=Depends(get_current_user),
):
    if not isinstance(payload.danhSachLop, list):
        raise HTTPException(status_code=400, detail="Dữ liệu không hợp lệ")

    # bảng thời gian học theo tiết — bám sát Node
    THOI_GIAN_HOC = {
        1: {"batDau": "07:00", "ketThuc": "07:50"},
        2: {"batDau": "07:50", "ketThuc": "08:40"},
        3: {"batDau": "08:50", "ketThuc": "09:40"},
        4: {"batDau": "09:40", "ketThuc": "10:30"},
        5: {"batDau": "10:40", "ketThuc": "11:30"},
        6: {"batDau": "13:00", "ketThuc": "13:50"},
        7: {"batDau": "13:50", "ketThuc": "14:40"},
        8: {"batDau": "14:50", "ketThuc": "15:40"},
        9: {"batDau": "15:40", "ketThuc": "16:30"},
        10: {"batDau": "16:40", "ketThuc": "17:30"},
    }

    async with pool.acquire() as conn:
        tr = conn.transaction()
        await tr.start()
        try:
            for item in payload.danhSachLop:
                if item.tietBatDau not in THOI_GIAN_HOC or item.tietKetThuc not in THOI_GIAN_HOC:
                    raise HTTPException(status_code=400, detail="Tiết bắt đầu/kết thúc không hợp lệ (1-10)")

                gio_bat_dau = THOI_GIAN_HOC[item.tietBatDau]["batDau"]
                gio_ket_thuc = THOI_GIAN_HOC[item.tietKetThuc]["ketThuc"]
                gio_hoc = f"{gio_bat_dau}-{gio_ket_thuc}"

                # Lấy mã môn & số lớp hiện có
                hp = await conn.fetchrow(
                    """
                    SELECT T2.ma_mon, T1.so_lop
                    FROM hoc_phan AS T1
                    JOIN mon_hoc AS T2 ON T1.mon_hoc_id = T2.id
                    WHERE T1.id = $1
                    """,
                    item.hocPhanId,
                )
                if not hp:
                    raise HTTPException(status_code=400, detail=f"Không tìm thấy học phần với id {item.hocPhanId}")

                ma_mon = hp["ma_mon"]
                so_lop_da_co = hp["so_lop"] or 0

                # Tạo N lớp
                for _ in range(item.soLuongLop):
                    so_lop_da_co += 1
                    so_thu_tu = str(so_lop_da_co).zfill(2)  # 01, 02, ...
                    ma_lop = f"{ma_mon}{so_thu_tu}"

                    await conn.execute(
                        """
                        INSERT INTO lop_hoc_phan (
                            hoc_phan_id, ma_lop,
                            tiet_bat_dau, tiet_ket_thuc, gio_hoc,
                            so_tiet_moi_buoi, tong_so_tiet,
                            ngay_bat_dau, ngay_ket_thuc, ngay_hoc, phong_hoc,
                            giang_vien_id
                        ) VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11,$12)
                        """,
                        item.hocPhanId,
                        ma_lop,
                        item.tietBatDau,
                        item.tietKetThuc,
                        gio_hoc,
                        item.soTietMoiBuoi,
                        item.tongSoTiet,
                        item.ngayBatDau,
                        item.ngayKetThuc,
                        item.ngayHoc,
                        item.phongHoc,
                        item.giangVienId,
                    )

                # Cập nhật tổng số lớp của học phần
                await conn.execute(
                    "UPDATE hoc_phan SET so_lop = $1 WHERE id = $2",
                    so_lop_da_co,
                    item.hocPhanId,
                )

            await tr.commit()
            return {"message": "Tạo lớp học phần thành công"}
        except HTTPException:
            await tr.rollback()
            raise
        except Exception as e:
            await tr.rollback()
            raise HTTPException(status_code=500, detail="Lỗi server")
