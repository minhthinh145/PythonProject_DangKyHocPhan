from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
import asyncpg

from app.api.deps import get_db_pool, get_current_user, authorize

router = APIRouter(prefix="/dang-ky", tags=["dang-ky"])


# ============================================================
# GET /api/dang-ky/available  (SV xem các lớp có thể đăng ký)
# ============================================================
@router.get("/available", dependencies=[Depends(authorize(["sinh_vien"]))])
async def list_available_lop(
    pool: asyncpg.Pool = Depends(get_db_pool),
    user=Depends(get_current_user),
):
    try:
        async with pool.acquire() as conn:
            # 1) kiểm tra phase
            phase_row = await conn.fetchrow(
                "SELECT trang_thai_phase FROM he_thong ORDER BY created_at DESC LIMIT 1"
            )
            current_phase = phase_row["trang_thai_phase"] if phase_row else 1
            if current_phase != 4:
                raise HTTPException(status_code=400, detail="Registration not available in current phase")

            # 2) học kỳ & niên khóa hiện tại (lấy id học kỳ để lọc)
            state_q = """
                SELECT hk.id AS hoc_ky_id, nk.id AS nien_khoa_id
                FROM hoc_ky hk
                JOIN nien_khoa nk ON hk.id_nien_khoa = nk.id
                WHERE hk.trang_thai_hien_tai = TRUE
            """
            state = await conn.fetchrow(state_q)
            if not state:
                raise HTTPException(status_code=400, detail="Không thể xác định học kỳ và niên khóa hiện tại")

            # 3) lớp có thể đăng ký
            q = """
                SELECT DISTINCT
                  lhp.*,
                  hp.ten_hoc_phan,
                  mh.ma_mon,
                  mh.ten_mon,
                  mh.so_tin_chi,
                  mh.loai_mon,
                  u.ho_ten AS ten_giang_vien,
                  k.ten_khoa,
                  CASE WHEN dkhp.id IS NOT NULL THEN TRUE ELSE FALSE END AS da_dang_ky
                FROM lop_hoc_phan lhp
                JOIN hoc_phan hp ON lhp.hoc_phan_id = hp.id
                JOIN mon_hoc mh ON hp.mon_hoc_id = mh.id
                JOIN khoa k ON mh.khoa_id = k.id
                JOIN ghi_danh gd ON gd.hoc_phan_id = hp.id
                LEFT JOIN giang_vien gv ON lhp.giang_vien_id = gv.id
                LEFT JOIN users u ON gv.id = u.id
                LEFT JOIN dang_ky_hoc_phan dkhp
                   ON dkhp.lop_hoc_phan_id = lhp.id
                  AND dkhp.sinh_vien_id = $1
                  AND dkhp.trang_thai = 'da_dang_ky'
                WHERE
                  gd.sinh_vien_id = $1
                  AND gd.trang_thai = 'da_ghi_danh'
                  AND lhp.so_luong_hien_tai < lhp.so_luong_toi_da
                  AND hp.id_hoc_ky = $2
                ORDER BY k.ten_khoa, mh.ten_mon, lhp.ma_lop
            """
            rows = await conn.fetch(q, user["id"], state["hoc_ky_id"])
        return [dict(r) for r in rows]
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(status_code=500, detail="Internal server error")


# ============================================================
# POST /api/dang-ky  (SV đăng ký 1 lớp học phần)
# ============================================================
class RegisterInput(BaseModel):
    lopHocPhanId: str

@router.post("", dependencies=[Depends(authorize(["sinh_vien"]))])
async def register_lop(
    payload: RegisterInput,
    pool: asyncpg.Pool = Depends(get_db_pool),
    user=Depends(get_current_user),
):
    try:
        async with pool.acquire() as conn:
            # 1) kiểm tra phase
            phase_row = await conn.fetchrow(
                "SELECT trang_thai_phase FROM he_thong ORDER BY created_at DESC LIMIT 1"
            )
            current_phase = phase_row["trang_thai_phase"] if phase_row else 1
            if current_phase != 4:
                raise HTTPException(status_code=400, detail="Registration not available in current phase")

            if not payload.lopHocPhanId:
                raise HTTPException(status_code=400, detail="Lop hoc phan ID required")

            tr = conn.transaction()
            await tr.start()
            try:
                # 2) bắt buộc đã ghi danh học phần chứa lớp này
                check_gd_q = """
                    SELECT gd.*
                    FROM ghi_danh gd
                    JOIN lop_hoc_phan lhp ON gd.hoc_phan_id = lhp.hoc_phan_id
                    WHERE gd.sinh_vien_id = $1
                      AND lhp.id = $2
                      AND gd.trang_thai = 'da_ghi_danh'
                """
                ok = await conn.fetchrow(check_gd_q, user["id"], payload.lopHocPhanId)
                if not ok:
                    await tr.rollback()
                    raise HTTPException(status_code=400, detail="Must register for hoc phan first")

                # 3) kiểm tra sức chứa
                cap_q = "SELECT so_luong_hien_tai, so_luong_toi_da FROM lop_hoc_phan WHERE id = $1"
                cap = await conn.fetchrow(cap_q, payload.lopHocPhanId)
                if not cap:
                    await tr.rollback()
                    raise HTTPException(status_code=404, detail="Lop hoc phan not found")
                if cap["so_luong_hien_tai"] >= cap["so_luong_toi_da"]:
                    await tr.rollback()
                    raise HTTPException(status_code=400, detail="Lop hoc phan is full")

                # 4) xung đột lịch
                conflict_q = """
                    SELECT COUNT(*) AS conflicts
                    FROM dang_ky_hoc_phan dkhp1
                    JOIN lop_hoc_phan lhp1 ON dkhp1.lop_hoc_phan_id = lhp1.id
                    JOIN lop_hoc_phan lhp2 ON lhp2.id = $2
                    WHERE dkhp1.sinh_vien_id = $1
                      AND dkhp1.trang_thai = 'da_dang_ky'
                      AND lhp1.ngay_hoc = lhp2.ngay_hoc
                      AND (
                          (lhp1.tiet_bat_dau <= lhp2.tiet_ket_thuc AND lhp1.tiet_ket_thuc >= lhp2.tiet_bat_dau)
                      )
                """
                c = await conn.fetchrow(conflict_q, user["id"], payload.lopHocPhanId)
                has_conflict = int(c["conflicts"]) > 0

                # 5) upsert đăng ký
                exist_q = "SELECT id FROM dang_ky_hoc_phan WHERE sinh_vien_id = $1 AND lop_hoc_phan_id = $2"
                exist = await conn.fetchrow(exist_q, user["id"], payload.lopHocPhanId)

                if exist:
                    upd_q = """
                        UPDATE dang_ky_hoc_phan
                        SET trang_thai = 'da_dang_ky',
                            ngay_dang_ky = CURRENT_TIMESTAMP,
                            co_xung_dot = $3
                        WHERE sinh_vien_id = $1 AND lop_hoc_phan_id = $2
                        RETURNING *
                    """
                    row = await conn.fetchrow(upd_q, user["id"], payload.lopHocPhanId, has_conflict)
                else:
                    ins_q = """
                        INSERT INTO dang_ky_hoc_phan (sinh_vien_id, lop_hoc_phan_id, co_xung_dot)
                        VALUES ($1, $2, $3)
                        RETURNING *
                    """
                    row = await conn.fetchrow(ins_q, user["id"], payload.lopHocPhanId, has_conflict)

                await tr.commit()
                return {"message": "Registration successful", "dangKy": dict(row), "hasConflict": has_conflict}
            except HTTPException:
                await tr.rollback()
                raise
            except Exception:
                await tr.rollback()
                raise
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(status_code=500, detail="Internal server error")


# ============================================================
# DELETE /api/dang-ky/{lopHocPhanId}  (SV hủy đăng ký)
# ============================================================
@router.delete("/{lopHocPhanId}", dependencies=[Depends(authorize(["sinh_vien"]))])
async def cancel_register(
    lopHocPhanId: str,
    pool: asyncpg.Pool = Depends(get_db_pool),
    user=Depends(get_current_user),
):
    try:
        async with pool.acquire() as conn:
            # 1) phase
            phase_row = await conn.fetchrow(
                "SELECT trang_thai_phase FROM he_thong ORDER BY created_at DESC LIMIT 1"
            )
            current_phase = phase_row["trang_thai_phase"] if phase_row else 1
            if current_phase != 4:
                raise HTTPException(status_code=400, detail="Cannot cancel registration in current phase")

            # 2) set trạng thái hủy
            q = """
                UPDATE dang_ky_hoc_phan
                SET trang_thai = 'da_huy'
                WHERE sinh_vien_id = $1 AND lop_hoc_phan_id = $2
                RETURNING *
            """
            row = await conn.fetchrow(q, user["id"], lopHocPhanId)
            if not row:
                raise HTTPException(status_code=404, detail="Registration not found")

            return {"message": "Registration cancelled successfully", "dangKy": dict(row)}
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(status_code=500, detail="Internal server error")
