from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException
import asyncpg

from app.api.deps import get_db_pool, authorize, get_current_user
from app.core.security import get_password_hash  # dùng để hash mật khẩu mới

router = APIRouter(tags=["pdt-update"])


# =====================================================
# Cập nhật SINH VIÊN
# =====================================================
@router.put("/update-sinh-vien/{id}")
async def update_sinh_vien(
    id: str,
    payload: dict,
    pool: asyncpg.Pool = Depends(get_db_pool),
    _auth=Depends(authorize(["phong_dao_tao"])),
):
    ma_so_sinh_vien: Optional[str] = payload.get("ma_so_sinh_vien")
    ho_ten: Optional[str] = payload.get("ho_ten")
    lop: Optional[str] = payload.get("lop")
    khoa_id: Optional[str] = payload.get("khoa_id")
    nganh_id: Optional[str] = payload.get("nganh_id")
    khoa_hoc: Optional[str] = payload.get("khoa_hoc")
    ngay_nhap_hoc: Optional[str] = payload.get("ngay_nhap_hoc")
    mat_khau: Optional[str] = payload.get("mat_khau")

    async with pool.acquire() as conn:
        tr = conn.transaction()
        await tr.start()
        try:
            # 1) Kiểm tra ngành thuộc khoa
            chk = await conn.fetchrow(
                "SELECT 1 FROM nganh_hoc WHERE id = $1 AND khoa_id = $2",
                nganh_id,
                khoa_id,
            )
            if not chk:
                await tr.rollback()
                raise HTTPException(status_code=400, detail="Ngành không thuộc khoa đã chọn")

            # 2) Update users.ho_ten
            await conn.execute("UPDATE users SET ho_ten = $1 WHERE id = $2", ho_ten, id)

            # 3) Update sinh_vien
            await conn.execute(
                """
                UPDATE sinh_vien
                SET ma_so_sinh_vien = $1,
                    lop = $2,
                    khoa_id = $3,
                    nganh_id = $4,
                    khoa_hoc = $5,
                    ngay_nhap_hoc = $6
                WHERE id = $7
                """,
                ma_so_sinh_vien,
                lop,
                khoa_id,
                nganh_id,
                khoa_hoc,
                ngay_nhap_hoc,
                id,
            )

            # 4) Nếu có mật khẩu mới -> cập nhật tai_khoan
            if mat_khau:
                user_row = await conn.fetchrow(
                    "SELECT tai_khoan_id FROM users WHERE id = $1", id
                )
                if not user_row:
                    await tr.rollback()
                    raise HTTPException(status_code=404, detail="Không tìm thấy user")

                hashed = get_password_hash(mat_khau)
                await conn.execute(
                    "UPDATE tai_khoan SET mat_khau = $1 WHERE id = $2",
                    hashed,
                    user_row["tai_khoan_id"],
                )

            await tr.commit()
            return {"message": "Cập nhật sinh viên thành công"}
        except HTTPException:
            raise
        except Exception as e:
            await tr.rollback()
            raise HTTPException(status_code=500, detail="Lỗi cập nhật sinh viên")


# =====================================================
# Cập nhật GIẢNG VIÊN
# =====================================================
@router.put("/update-giang-vien/{id}")
async def update_giang_vien(
    id: str,
    payload: dict,
    pool: asyncpg.Pool = Depends(get_db_pool),
    _auth=Depends(authorize(["phong_dao_tao"])),
):
    ma_nhan_vien = payload.get("ma_nhan_vien")
    ho_ten = payload.get("ho_ten")
    khoa_id = payload.get("khoa_id")
    trinh_do = payload.get("trinh_do")
    kinh_nghiem_giang_day = payload.get("kinh_nghiem_giang_day")

    async with pool.acquire() as conn:
        tr = conn.transaction()
        await tr.start()
        try:
            await conn.execute(
                "UPDATE users SET ma_nhan_vien = $1, ho_ten = $2 WHERE id = $3",
                ma_nhan_vien,
                ho_ten,
                id,
            )
            await conn.execute(
                """
                UPDATE giang_vien
                SET khoa_id = $1,
                    trinh_do = $2,
                    kinh_nghiem_giang_day = $3
                WHERE id = $4
                """,
                khoa_id,
                trinh_do,
                kinh_nghiem_giang_day,
                id,
            )
            await tr.commit()
            return {"message": "Cập nhật giảng viên thành công"}
        except Exception:
            await tr.rollback()
            raise HTTPException(status_code=500, detail="Lỗi cập nhật giảng viên")


# =====================================================
# Cập nhật MÔN HỌC (+ ngành liên kết)
# =====================================================
@router.put("/update-mon-hoc/{id}")
async def update_mon_hoc(
    id: str,
    payload: dict,
    pool: asyncpg.Pool = Depends(get_db_pool),
    _auth=Depends(authorize(["phong_dao_tao"])),
):
    ma_mon = payload.get("ma_mon")
    ten_mon = payload.get("ten_mon")
    so_tin_chi = payload.get("so_tin_chi")
    khoa_id = payload.get("khoa_id")
    loai_mon = payload.get("loai_mon") or "chuyen_nganh"
    la_mon_chung = bool(payload.get("la_mon_chung", False))
    thu_tu_hoc = payload.get("thu_tu_hoc") or 1
    nganh_ids: List[str] = payload.get("nganh_ids") or []

    async with pool.acquire() as conn:
        tr = conn.transaction()
        await tr.start()
        try:
            # 1) Update mon_hoc
            await conn.execute(
                """
                UPDATE mon_hoc
                SET ma_mon = $1,
                    ten_mon = $2,
                    so_tin_chi = $3,
                    khoa_id = $4,
                    loai_mon = $5,
                    la_mon_chung = $6,
                    thu_tu_hoc = $7
                WHERE id = $8
                """,
                ma_mon,
                ten_mon,
                so_tin_chi,
                khoa_id,
                loai_mon,
                la_mon_chung,
                thu_tu_hoc,
                id,
            )

            # 2) Cập nhật lại liên kết ngành
            await conn.execute("DELETE FROM mon_hoc_nganh WHERE mon_hoc_id = $1", id)
            if nganh_ids:
                # build multi values
                values_sql = ",".join(
                    f"($1, ${i+2})" for i in range(len(nganh_ids))
                )
                await conn.execute(
                    f"""
                    INSERT INTO mon_hoc_nganh (mon_hoc_id, nganh_id)
                    VALUES {values_sql}
                    ON CONFLICT (mon_hoc_id, nganh_id) DO NOTHING
                    """,
                    id,
                    *nganh_ids,
                )

            await tr.commit()
            return {"message": "Cập nhật môn học thành công"}
        except Exception:
            await tr.rollback()
            raise HTTPException(status_code=500, detail="Lỗi cập nhật môn học")


# =====================================================
# SHOW data để cập nhật
# =====================================================
@router.get("/show-update-sinh-vien/{id}")
async def show_update_sinh_vien(
    id: str,
    pool: asyncpg.Pool = Depends(get_db_pool),
    _auth=Depends(authorize(["phong_dao_tao"])),
):
    async with pool.acquire() as conn:
        row = await conn.fetchrow(
            """
            SELECT
              sv.ma_so_sinh_vien,
              u.ho_ten,
              sv.lop,
              tk.ten_dang_nhap,
              tk.mat_khau,         -- cảnh báo: đây là hash
              sv.khoa_id,
              sv.nganh_id,
              sv.khoa_hoc,
              sv.ngay_nhap_hoc
            FROM sinh_vien sv
            JOIN users u ON u.id = sv.id
            JOIN tai_khoan tk ON u.tai_khoan_id = tk.id
            WHERE sv.id = $1
            """,
            id,
        )
        if not row:
            raise HTTPException(status_code=404, detail="Không tìm thấy sinh viên")
        return dict(row)


@router.get("/show-update-giang-vien/{id}")
async def show_update_giang_vien(
    id: str,
    pool: asyncpg.Pool = Depends(get_db_pool),
    _auth=Depends(authorize(["phong_dao_tao"])),
):
    async with pool.acquire() as conn:
        row = await conn.fetchrow(
            """
            SELECT u.ho_ten, u.ma_nhan_vien, gv.khoa_id, gv.trinh_do, gv.kinh_nghiem_giang_day
            FROM giang_vien gv
            JOIN users u ON u.id = gv.id
            WHERE u.id = $1
            """,
            id,
        )
        if not row:
            raise HTTPException(status_code=404, detail="Không tìm thấy giảng viên")
        return dict(row)


@router.get("/show-update-mon-hoc/{id}")
async def show_update_mon_hoc(
    id: str,
    pool: asyncpg.Pool = Depends(get_db_pool),
    _auth=Depends(authorize(["phong_dao_tao"])),
):
    async with pool.acquire() as conn:
        mon = await conn.fetchrow(
            """
            SELECT id, ma_mon, ten_mon, so_tin_chi, khoa_id, loai_mon, la_mon_chung, thu_tu_hoc
            FROM mon_hoc
            WHERE id = $1
            """,
            id,
        )
        if not mon:
            raise HTTPException(status_code=404, detail="Không tìm thấy môn học")
        rows = await conn.fetch(
            "SELECT nganh_id FROM mon_hoc_nganh WHERE mon_hoc_id = $1", id
        )
        return {**dict(mon), "nganh_ids": [r["nganh_id"] for r in rows]}


# =====================================================
# PDT cập nhật LỚP HỌC PHẦN
# =====================================================
@router.put("/pdt/cap-nhat-lop-hoc-phan/{id}")
async def cap_nhat_lop_hoc_phan(
    id: str,
    payload: dict,
    pool: asyncpg.Pool = Depends(get_db_pool),
    _auth=Depends(authorize(["phong_dao_tao"])),
):
    hocPhanId = payload.get("hocPhanId")
    giangVienId = payload.get("giangVienId")
    tietBatDau = payload.get("tietBatDau")
    tietKetThuc = payload.get("tietKetThuc")
    soTietMoiBuoi = payload.get("soTietMoiBuoi")
    tongSoTiet = payload.get("tongSoTiet")
    ngayBatDau = payload.get("ngayBatDau")
    ngayKetThuc = payload.get("ngayKetThuc")
    ngayHoc = payload.get("ngayHoc")
    phongHoc = payload.get("phongHoc")

    async with pool.acquire() as conn:
        tr = conn.transaction()
        await tr.start()
        try:
            # lớp hiện tại
            cur = await conn.fetchrow(
                "SELECT hoc_phan_id FROM lop_hoc_phan WHERE id = $1", id
            )
            if not cur:
                await tr.rollback()
                raise HTTPException(status_code=404, detail="Không tìm thấy lớp học phần")

            old_hoc_phan_id = cur["hoc_phan_id"]
            maLop = None

            # Nếu đổi học phần -> phát sinh mã lớp mới
            if hocPhanId and hocPhanId != old_hoc_phan_id:
                # Lấy base code: ưu tiên hoc_phan.ma_hoc_phan; nếu không có thì dùng mon_hoc.ma_mon
                hp = await conn.fetchrow(
                    """
                    SELECT hp.ma_hoc_phan, mh.ma_mon
                    FROM hoc_phan hp
                    JOIN mon_hoc mh ON hp.mon_hoc_id = mh.id
                    WHERE hp.id = $1
                    """,
                    hocPhanId,
                )
                if not hp:
                    await tr.rollback()
                    raise HTTPException(status_code=404, detail=f"Không tìm thấy học phần {hocPhanId}")

                base_code = hp["ma_hoc_phan"] or hp["ma_mon"]

                cnt = await conn.fetchval(
                    "SELECT COUNT(*)::int FROM lop_hoc_phan WHERE hoc_phan_id = $1",
                    hocPhanId,
                )
                so_thu_tu = (cnt or 0) + 1
                maLop = f"{base_code}{so_thu_tu:02d}"

            # Cập nhật lớp với COALESCE như Node
            await conn.execute(
                """
                UPDATE lop_hoc_phan
                SET hoc_phan_id     = COALESCE($1, hoc_phan_id),
                    ma_lop          = COALESCE($2, ma_lop),
                    tiet_bat_dau    = COALESCE($3, tiet_bat_dau),
                    tiet_ket_thuc   = COALESCE($4, tiet_ket_thuc),
                    so_tiet_moi_buoi= COALESCE($5, so_tiet_moi_buoi),
                    tong_so_tiet    = COALESCE($6, tong_so_tiet),
                    ngay_bat_dau    = COALESCE($7, ngay_bat_dau),
                    ngay_ket_thuc   = COALESCE($8, ngay_ket_thuc),
                    ngay_hoc        = COALESCE($9, ngay_hoc),
                    phong_hoc       = COALESCE($10, phong_hoc),
                    giang_vien_id   = COALESCE($11, giang_vien_id)
                WHERE id = $12
                """,
                hocPhanId,
                maLop,
                tietBatDau,
                tietKetThuc,
                soTietMoiBuoi,
                tongSoTiet,
                ngayBatDau,
                ngayKetThuc,
                ngayHoc,
                phongHoc,
                giangVienId,
                id,
            )

            await tr.commit()
            return {"message": "Cập nhật lớp học phần thành công"}
        except HTTPException:
            raise
        except Exception as e:
            await tr.rollback()
            raise HTTPException(status_code=500, detail="Lỗi server khi cập nhật lớp học phần")
