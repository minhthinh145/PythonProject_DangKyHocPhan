# app/api/routes/de_xuat_hoc_phan.py
from fastapi import APIRouter, Depends, HTTPException, status, Query
from pydantic import BaseModel
from typing import List, Optional, Literal
import asyncpg

from app.presentation.deps import get_db_pool, get_current_user, authorize

router = APIRouter(prefix="/de-xuat-hoc-phan", tags=["de-xuat-hoc-phan"])

# ============================================================
# GET /api/de-xuat-hoc-phan  (lọc theo trangThai, idHocKy) — KHỚP NODE
# ============================================================
@router.get("")
async def list_de_xuat(
    trangThai: Optional[str] = Query(None),
    idHocKy: Optional[str] = Query(None),
    pool: asyncpg.Pool = Depends(get_db_pool),
    user=Depends(get_current_user),
):
    try:
        q = """
            SELECT dxhp.*,
                   mh.ma_mon, mh.ten_mon, mh.so_tin_chi,
                   k.ten_khoa,
                   u1.ho_ten AS ten_tro_ly,
                   u2.ho_ten AS ten_truong_khoa,
                   u3.ho_ten AS ten_giang_vien
            FROM de_xuat_hoc_phan dxhp
            JOIN mon_hoc mh       ON dxhp.mon_hoc_id      = mh.id
            JOIN khoa k           ON mh.khoa_id           = k.id
            JOIN tro_ly_khoa tlk  ON dxhp.tro_ly_khoa_id  = tlk.id
            JOIN users u1         ON tlk.id               = u1.id
            LEFT JOIN truong_khoa tk ON dxhp.truong_khoa_id = tk.id
            LEFT JOIN users u2    ON tk.id                = u2.id
            LEFT JOIN giang_vien gv ON dxhp.giang_vien_id = gv.id
            LEFT JOIN users u3    ON gv.id                = u3.id
            LEFT JOIN hoc_ky hk   ON hk.id                = dxhp.id_hoc_ky
            WHERE 1=1
        """
        params = []
        i = 0

        if idHocKy:
            i += 1
            q += f" AND hk.id = ${i}"
            params.append(idHocKy)

        if trangThai:
            i += 1
            q += f" AND dxhp.trang_thai = ${i}"
            params.append(trangThai)

        async with pool.acquire() as conn:
            rows = await conn.fetch(q, *params)
        return [dict(r) for r in rows]
    except Exception:
        raise HTTPException(status_code=500, detail="Internal server error")


# ============================================================
# POST /api/de-xuat-hoc-phan/multi (role: tro_ly_khoa) — KHỚP NODE
# ============================================================
class DeXuatItem(BaseModel):
    mon_hoc_id: str
    so_luong_lop: int
    giang_vien_id: Optional[str] = None

class MultiDeXuatInput(BaseModel):
    danhSachDeXuat: List[DeXuatItem]

@router.post("/multi", dependencies=[Depends(authorize(["tro_ly_khoa"]))])
async def create_multi_dexuat(
    payload: MultiDeXuatInput,
    pool: asyncpg.Pool = Depends(get_db_pool),
    user=Depends(get_current_user),
):
    danh_sach = payload.danhSachDeXuat
    if not danh_sach:
        raise HTTPException(
            status_code=400,
            detail="Dữ liệu đề xuất không hợp lệ. Vui lòng gửi một mảng không rỗng.",
        )

    async with pool.acquire() as conn:
        tr = conn.transaction()
        await tr.start()
        try:
            hk_row = await conn.fetchrow("SELECT id FROM hoc_ky WHERE trang_thai_hien_tai = TRUE")
            if not hk_row:
                raise HTTPException(
                    status_code=500,
                    detail="Không có học kỳ nào đang được thiết lập là học kỳ hiện tại.",
                )
            current_hk_id = hk_row["id"]

            insert_sql = """
                INSERT INTO de_xuat_hoc_phan (
                    mon_hoc_id,
                    tro_ly_khoa_id,
                    so_luong_lop,
                    id_hoc_ky,
                    giang_vien_id
                )
                VALUES ($1, $2, $3, $4, $5)
                RETURNING id
            """
            for dx in danh_sach:
                if not dx.mon_hoc_id or not dx.so_luong_lop:
                    raise HTTPException(
                        status_code=400,
                        detail="Thông tin đề xuất không đầy đủ (thiếu mon_hoc_id hoặc so_luong_lop).",
                    )
                await conn.execute(
                    insert_sql,
                    dx.mon_hoc_id,
                    user["id"],
                    dx.so_luong_lop,
                    current_hk_id,
                    dx.giang_vien_id or None,
                )
            await tr.commit()
            return {"message": "Tạo đề xuất học phần thành công."}
        except HTTPException:
            await tr.rollback()
            raise
        except Exception as e:
            await tr.rollback()
            raise HTTPException(status_code=500, detail=str(e))


# ============================================================
# PUT /api/de-xuat-hoc-phan/{id}/approve — KHỚP NODE
# ============================================================
class ApproveInput(BaseModel):
    action: Literal["approve", "reject"]
    ghiChu: Optional[str] = None

@router.put("/{id}/approve")
async def approve_dexuat(
    id: str,
    payload: ApproveInput,
    pool: asyncpg.Pool = Depends(get_db_pool),
    user=Depends(get_current_user),
):
    action = payload.action
    if action not in ("approve", "reject"):
        raise HTTPException(status_code=400, detail="Invalid action")

    async with pool.acquire() as conn:
        # lấy đề xuất hiện tại
        current = await conn.fetchrow("SELECT * FROM de_xuat_hoc_phan WHERE id = $1", id)
        if not current:
            raise HTTPException(status_code=404, detail="De xuat not found")

        new_status = None
        set_parts = []
        values = [id]  # $1 = id in WHERE

        # xác định trạng thái mới & các field cần set theo role
        if user.get("loai_tai_khoan") == "truong_khoa":
            if current["trang_thai"] != "cho_duyet":
                raise HTTPException(status_code=400, detail="Cannot approve at this stage")

            check_q = """
                SELECT tk.*
                FROM truong_khoa tk
                JOIN khoa k   ON tk.khoa_id = k.id
                JOIN mon_hoc mh ON mh.khoa_id = k.id
                WHERE mh.id = $1 AND tk.id = $2
            """
            ok = await conn.fetchrow(check_q, current["mon_hoc_id"], user["id"])
            if not ok:
                raise HTTPException(status_code=403, detail="Not authorized for this khoa")

            new_status = "truong_khoa_duyet" if action == "approve" else "tu_choi"
            # thêm truong_khoa_id
            set_parts.append(f"truong_khoa_id = ${len(values)+1}")
            values.append(user["id"])

        elif user.get("loai_tai_khoan") == "phong_dao_tao":
            if current["trang_thai"] != "truong_khoa_duyet":
                raise HTTPException(status_code=400, detail="Cannot approve at this stage")
            new_status = "pdt_duyet" if action == "approve" else "tu_choi"

        else:
            raise HTTPException(status_code=403, detail="Not authorized to approve")

        # set trạng thái + thời gian duyệt + ghi chú (nếu có)
        set_parts.append(f"trang_thai = ${len(values)+1}")
        values.append(new_status)
        set_parts.append("ngay_duyet = NOW()")  # tương đương new Date() phía Node
        if payload.ghiChu is not None:
            set_parts.append(f"ghi_chu = ${len(values)+1}")
            values.append(payload.ghiChu)

        update_sql = f"""
            UPDATE de_xuat_hoc_phan
            SET {", ".join(set_parts)}
            WHERE id = $1
            RETURNING *
        """
        updated = await conn.fetchrow(update_sql, *values)

        # Nếu PDT duyệt -> tạo học phần
        if new_status == "pdt_duyet":
            create_hp_sql = """
                INSERT INTO hoc_phan (mon_hoc_id, ten_hoc_phan, so_lop, trang_thai_mo, id_hoc_ky)
                SELECT
                    mon_hoc_id,
                    (SELECT ten_mon FROM mon_hoc WHERE id = mon_hoc_id),
                    so_luong_lop,
                    TRUE,
                    (SELECT id FROM hoc_ky WHERE trang_thai_hien_tai = TRUE)
                FROM de_xuat_hoc_phan
                WHERE id = $1
                RETURNING *
            """
            await conn.fetchrow(create_hp_sql, id)

        return {
            "message": f"De xuat {action}d successfully",
            "deXuat": dict(updated) if updated else None,
        }
# ============================================================
# POST /api/de-xuat-hoc-phan/bulk-update
# ============================================================  
class BulkUpdateInput(BaseModel):
    ids: List[str]
    hanhDong: Literal["duyet", "tu_choi"]

@router.post("/bulk-update")
async def bulk_update_de_xuat(
    payload: BulkUpdateInput,
    pool: asyncpg.Pool = Depends(get_db_pool),
    user=Depends(get_current_user),
):
    ids = payload.ids or []
    if not ids:
        raise HTTPException(status_code=400, detail="Danh sách đề xuất không hợp lệ")

    # Xác định quyền & trạng thái theo vai trò, đúng như Node
    if user.get("loai_tai_khoan") == "truong_khoa":
        trang_thai_hien_tai = "cho_duyet"
        trang_thai_moi = "truong_khoa_duyet" if payload.hanhDong == "duyet" else "tu_choi"
    elif user.get("loai_tai_khoan") == "phong_dao_tao":
        trang_thai_hien_tai = "truong_khoa_duyet"
        trang_thai_moi = "pdt_duyet" if payload.hanhDong == "duyet" else "tu_choi"
    else:
        raise HTTPException(status_code=403, detail="Không có quyền")

    sql = """
        UPDATE de_xuat_hoc_phan
        SET trang_thai = $1,
            ngay_duyet = CURRENT_TIMESTAMP,
            truong_khoa_id = CASE
                WHEN $3 = 'truong_khoa' THEN $2
                ELSE truong_khoa_id
            END
        WHERE id = ANY($4) AND trang_thai = $5
    """
    async with pool.acquire() as conn:
        status_str = await conn.execute(
            sql,
            trang_thai_moi,
            user["id"],
            user["loai_tai_khoan"],
            ids,                     # nếu cột id là uuid[], bạn có thể cần cast: ids::uuid[]
            trang_thai_hien_tai,
        )

    # asyncpg.execute trả chuỗi kiểu "UPDATE 3" -> lấy số ở cuối
    try:
        row_count = int(status_str.split()[-1])
    except Exception:
        row_count = 0

    return {"message": "Cập nhật thành công", "rowCount": row_count}
