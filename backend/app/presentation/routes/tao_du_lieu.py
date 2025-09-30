from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from typing import List, Optional
import asyncpg

from app.api.deps import get_db_pool
from app.core.security import get_password_hash  # đã dùng ở phần auth

router = APIRouter(tags=["tao-du-lieu"])

# ================================
# 1) POST /api/tao-sinh-vien
# ================================
class TaoSinhVienInput(BaseModel):
    ma_so_sinh_vien: str
    ho_ten: str
    lop: Optional[str] = None
    khoa_id: str
    nganh_id: str
    khoa_hoc: Optional[str] = None
    ngay_nhap_hoc: Optional[str] = None  # 'YYYY-MM-DD'

@router.post("/tao-sinh-vien")
async def tao_sinh_vien(
    body: TaoSinhVienInput,
    pool: asyncpg.Pool = Depends(get_db_pool),
):
    ten_dang_nhap = body.ma_so_sinh_vien
    mat_khau = get_password_hash("12345")

    async with pool.acquire() as conn:
        tr = conn.transaction()
        await tr.start()
        try:
            # 1) ngành thuộc khoa?
            check = await conn.fetchrow(
                "SELECT 1 FROM nganh_hoc WHERE id = $1 AND khoa_id = $2",
                body.nganh_id, body.khoa_id
            )
            if not check:
                await tr.rollback()
                raise HTTPException(status_code=400, detail="Ngành không thuộc khoa đã chọn")

            # 2) tạo tài khoản
            tk = await conn.fetchrow(
                """
                INSERT INTO tai_khoan (ten_dang_nhap, mat_khau, loai_tai_khoan)
                VALUES ($1, $2, 'sinh_vien')
                RETURNING id
                """,
                ten_dang_nhap, mat_khau
            )

            # 3) users
            user = await conn.fetchrow(
                "INSERT INTO users (ho_ten, tai_khoan_id) VALUES ($1, $2) RETURNING id",
                body.ho_ten, tk["id"]
            )

            # 4) sinh_vien
            await conn.execute(
                """
                INSERT INTO sinh_vien (id, ma_so_sinh_vien, lop, khoa_id, nganh_id, khoa_hoc, ngay_nhap_hoc)
                VALUES ($1, $2, $3, $4, $5, $6, $7)
                """,
                user["id"],
                body.ma_so_sinh_vien,
                body.lop,
                body.khoa_id,
                body.nganh_id,
                body.khoa_hoc,
                body.ngay_nhap_hoc,
            )

            await tr.commit()
            return {"message": "Thêm sinh viên thành công"}
        except asyncpg.UniqueViolationError:
            await tr.rollback()
            raise HTTPException(status_code=400, detail="Mã số sinh viên hoặc tài khoản đã tồn tại")
        except HTTPException:
            raise
        except Exception as e:
            await tr.rollback()
            raise HTTPException(status_code=500, detail="Lỗi thêm sinh viên")


# ================================
# 2) POST /api/tao-giang-vien
# ================================
class TaoGiangVienInput(BaseModel):
    ma_nhan_vien: str
    ho_ten: str
    khoa_id: str
    trinh_do: Optional[str] = None
    kinh_nghiem_giang_day: Optional[str] = None

@router.post("/tao-giang-vien")
async def tao_giang_vien(
    body: TaoGiangVienInput,
    pool: asyncpg.Pool = Depends(get_db_pool),
):
    async with pool.acquire() as conn:
        tr = conn.transaction()
        await tr.start()
        try:
            user = await conn.fetchrow(
                "INSERT INTO users (ma_nhan_vien, ho_ten) VALUES ($1, $2) RETURNING id",
                body.ma_nhan_vien, body.ho_ten
            )
            await conn.execute(
                """
                INSERT INTO giang_vien (id, khoa_id, trinh_do, kinh_nghiem_giang_day)
                VALUES ($1, $2, $3, $4)
                """,
                user["id"], body.khoa_id, body.trinh_do, body.kinh_nghiem_giang_day
            )
            await tr.commit()
            return {"message": "Thêm giảng viên thành công"}
        except asyncpg.UniqueViolationError:
            await tr.rollback()
            raise HTTPException(status_code=400, detail="Mã nhân viên đã tồn tại")
        except Exception:
            await tr.rollback()
            raise HTTPException(status_code=500, detail="Lỗi thêm giảng viên")


# ================================
# 3) POST /api/tao-mon-hoc
# ================================
class TaoMonHocInput(BaseModel):
    ma_mon: str
    ten_mon: str
    so_tin_chi: int = Field(gt=0)
    khoa_id: str
    loai_mon: Optional[str] = "chuyen_nganh"
    la_mon_chung: Optional[bool] = False
    thu_tu_hoc: Optional[int] = 1
    nganh_ids: Optional[List[str]] = None  # mảng UUID

@router.post("/tao-mon-hoc")
async def tao_mon_hoc(
    body: TaoMonHocInput,
    pool: asyncpg.Pool = Depends(get_db_pool),
):
    async with pool.acquire() as conn:
        tr = conn.transaction()
        await tr.start()
        try:
            # 1) insert mon_hoc
            row = await conn.fetchrow(
                """
                INSERT INTO mon_hoc (ma_mon, ten_mon, so_tin_chi, khoa_id, loai_mon, la_mon_chung, thu_tu_hoc)
                VALUES ($1,$2,$3,$4,$5,$6,$7)
                RETURNING id
                """,
                body.ma_mon, body.ten_mon, body.so_tin_chi, body.khoa_id,
                body.loai_mon or "chuyen_nganh",
                body.la_mon_chung or False,
                body.thu_tu_hoc or 1
            )
            mon_hoc_id = row["id"]

            # 2) mon_hoc_nganh
            if body.nganh_ids:
                # tạo VALUES ($1, $2), ($1, $3), ...
                values_placeholders = ", ".join(
                    f"($1, ${i+2})" for i in range(len(body.nganh_ids))
                )
                sql = f"""
                    INSERT INTO mon_hoc_nganh (mon_hoc_id, nganh_id)
                    VALUES {values_placeholders}
                    ON CONFLICT (mon_hoc_id, nganh_id) DO NOTHING
                """
                await conn.execute(sql, mon_hoc_id, *body.nganh_ids)

            await tr.commit()
            return {"message": "Thêm môn học thành công"}
        except asyncpg.UniqueViolationError:
            await tr.rollback()
            raise HTTPException(status_code=400, detail="Mã môn đã tồn tại")
        except Exception as e:
            await tr.rollback()
            raise HTTPException(status_code=500, detail="Lỗi thêm môn học")
