from fastapi import APIRouter, Depends, HTTPException
import asyncpg

from app.api.deps import get_db_pool, get_current_user, authorize

router = APIRouter(tags=["pdt-delete"])


# ===========================
# Xóa sinh viên theo mã số SV
# ===========================
@router.delete("/xoa-sinh-vien/{maSoSV}")
async def xoa_sinh_vien(
    maSoSV: str,
    pool: asyncpg.Pool = Depends(get_db_pool),
    user=Depends(authorize(["phong_dao_tao"])),
):
    async with pool.acquire() as conn:
        tr = conn.transaction()
        await tr.start()
        try:
            user_row = await conn.fetchrow(
                """
                SELECT sv.id AS user_id
                FROM sinh_vien sv
                WHERE sv.ma_so_sinh_vien = $1
                """,
                maSoSV,
            )
            if not user_row:
                await tr.rollback()
                raise HTTPException(status_code=404, detail="Sinh viên không tồn tại")

            user_id = user_row["user_id"]

            # Nếu DB không có CASCADE, thứ tự xóa như Node
            await conn.execute("DELETE FROM sinh_vien WHERE id = $1", user_id)
            await conn.execute("DELETE FROM users WHERE id = $1", user_id)
            await conn.execute(
                "DELETE FROM tai_khoan WHERE ten_dang_nhap = $1", maSoSV
            )

            await tr.commit()
            return {"message": "Xóa sinh viên thành công"}
        except asyncpg.ForeignKeyViolationError:
            await tr.rollback()
            raise HTTPException(
                status_code=409,
                detail="Không thể xóa do còn dữ liệu liên quan. Hãy cấu hình ON DELETE CASCADE hoặc xóa dữ liệu phụ thuộc trước.",
            )
        except Exception as e:
            await tr.rollback()
            raise HTTPException(status_code=500, detail="Lỗi xóa sinh viên")


# =============================
# Xóa giảng viên theo mã NV
# =============================
@router.delete("/xoa-giang-vien/{maNhanVien}")
async def xoa_giang_vien(
    maNhanVien: str,
    pool: asyncpg.Pool = Depends(get_db_pool),
    user=Depends(authorize(["phong_dao_tao"])),
):
    async with pool.acquire() as conn:
        tr = conn.transaction()
        await tr.start()
        try:
            user_row = await conn.fetchrow(
                "SELECT id FROM users WHERE ma_nhan_vien = $1", maNhanVien
            )
            if not user_row:
                await tr.rollback()
                raise HTTPException(status_code=404, detail="Giảng viên không tồn tại")

            user_id = user_row["id"]

            await conn.execute("DELETE FROM giang_vien WHERE id = $1", user_id)
            await conn.execute("DELETE FROM users WHERE id = $1", user_id)

            await tr.commit()
            return {"message": "Xóa giảng viên thành công"}
        except asyncpg.ForeignKeyViolationError:
            await tr.rollback()
            raise HTTPException(
                status_code=409,
                detail="Không thể xóa do còn dữ liệu liên quan. Hãy cấu hình ON DELETE CASCADE hoặc xóa dữ liệu phụ thuộc trước.",
            )
        except Exception:
            await tr.rollback()
            raise HTTPException(status_code=500, detail="Lỗi xóa giảng viên")


# =============================
# Xóa môn học theo id
# =============================
@router.delete("/xoa-mon-hoc/{id}")
async def xoa_mon_hoc(
    id: str,
    pool: asyncpg.Pool = Depends(get_db_pool),
    user=Depends(authorize(["phong_dao_tao"])),
):
    async with pool.acquire() as conn:
        tr = conn.transaction()
        await tr.start()
        try:
            # Xóa liên kết mon_hoc_nganh
            await conn.execute("DELETE FROM mon_hoc_nganh WHERE mon_hoc_id = $1", id)

            result = await conn.execute(
                "DELETE FROM mon_hoc WHERE id = $1", id
            )
            # asyncpg trả về 'DELETE <count>'
            deleted = int(result.split()[-1]) if result.startswith("DELETE") else 0
            if deleted == 0:
                await tr.rollback()
                raise HTTPException(status_code=404, detail="Môn học không tồn tại")

            await tr.commit()
            return {"message": "Xóa môn học thành công"}
        except asyncpg.ForeignKeyViolationError:
            await tr.rollback()
            raise HTTPException(
                status_code=409,
                detail="Không thể xóa do còn dữ liệu liên quan (học phần, lớp học phần...). Cần xóa dữ liệu phụ thuộc hoặc dùng CASCADE.",
            )
        except Exception:
            await tr.rollback()
            raise HTTPException(status_code=500, detail="Lỗi xóa môn học")


# ===========================================
# Xóa lớp học phần theo id + lưu lịch sử xóa
# ===========================================
@router.delete("/xoa-lop-hoc-phan/{id}")
async def xoa_lop_hoc_phan(
    id: str,
    pool: asyncpg.Pool = Depends(get_db_pool),
    current_user=Depends(get_current_user),  # để lấy id người xóa
    _auth=Depends(authorize(["phong_dao_tao"])),
):
    async with pool.acquire() as conn:
        tr = conn.transaction()
        await tr.start()
        try:
            # Lấy đầy đủ thông tin để ghi lịch sử (join để có tên HP, tên GV, "địa điểm")
            lhp = await conn.fetchrow(
                """
                SELECT
                  lhp.*,
                  hp.ten_hoc_phan,
                  u.ho_ten AS ten_giang_vien,
                  k.ten_khoa AS dia_diem
                FROM lop_hoc_phan lhp
                JOIN hoc_phan hp        ON lhp.hoc_phan_id  = hp.id
                LEFT JOIN giang_vien gv ON lhp.giang_vien_id = gv.id
                LEFT JOIN users u       ON gv.id            = u.id
                LEFT JOIN khoa k        ON gv.khoa_id       = k.id
                WHERE lhp.id = $1
                """,
                id,
            )
            if not lhp:
                await tr.rollback()
                raise HTTPException(status_code=404, detail="Không tìm thấy lớp học phần")

            # Ghi lịch sử
            await conn.execute(
                """
                INSERT INTO lich_su_xoa_lop_hoc_phan (
                  lop_hoc_phan_id, ma_lop, ten_hoc_phan, ten_giang_vien,
                  so_luong_toi_da, so_luong_hien_tai, phong_hoc, ngay_hoc, gio_hoc,
                  ngay_bat_dau, ngay_ket_thuc, tong_so_tiet, dia_diem, nguoi_xoa
                ) VALUES (
                  $1, $2, $3, $4,
                  $5, $6, $7, $8, $9,
                  $10, $11, $12, $13, $14
                )
                """,
                lhp["id"],
                lhp["ma_lop"],
                lhp.get("ten_hoc_phan"),
                lhp.get("ten_giang_vien"),
                lhp.get("so_luong_toi_da"),
                lhp.get("so_luong_hien_tai"),
                lhp.get("phong_hoc"),
                lhp.get("ngay_hoc"),
                lhp.get("gio_hoc"),
                lhp.get("ngay_bat_dau"),
                lhp.get("ngay_ket_thuc"),
                lhp.get("tong_so_tiet"),
                lhp.get("dia_diem"),
                str(current_user["id"]) if isinstance(current_user.get("id"), (bytes, bytearray)) else current_user.get("id"),
            )

            # Xóa lớp học phần
            await conn.execute("DELETE FROM lop_hoc_phan WHERE id = $1", id)

            await tr.commit()
            return {"success": True, "message": "Đã xóa lớp học phần và lưu lịch sử thành công"}
        except Exception:
            await tr.rollback()
            raise HTTPException(status_code=500, detail="Lỗi khi xóa lớp học phần")


# ==============================
# Lấy lịch sử xóa lớp học phần
# ==============================
@router.get("/lich-su-xoa-lop-hoc-phan")
async def lich_su_xoa_lhp(
    pool: asyncpg.Pool = Depends(get_db_pool),
    _auth=Depends(authorize(["phong_dao_tao"])),
):
    try:
        async with pool.acquire() as conn:
            rows = await conn.fetch(
                "SELECT * FROM lich_su_xoa_lop_hoc_phan ORDER BY thoi_gian_xoa DESC"
            )
        return {"success": True, "data": [dict(r) for r in rows]}
    except Exception:
        raise HTTPException(status_code=500, detail="Lỗi khi lấy lịch sử")
