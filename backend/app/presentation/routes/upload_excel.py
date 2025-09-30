from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
import asyncpg
from typing import List, Dict, Any, Optional
from io import BytesIO
from datetime import datetime, date
from openpyxl import load_workbook

from app.api.deps import get_db_pool
from app.core.security import get_password_hash  # đã dùng ở phần auth

router = APIRouter(tags=["upload-excel"])

# =============== helpers ===============
def _xlsx_to_dicts(xlsx_bytes: bytes) -> List[Dict[str, Any]]:
    """
    Đọc file .xlsx -> list[dict] theo header dòng 1.
    """
    wb = load_workbook(BytesIO(xlsx_bytes), data_only=True)
    ws = wb.active
    headers = []
    for c in ws[1]:
        headers.append((c.value or "").strip() if isinstance(c.value, str) else (c.value or ""))
    rows = []
    for r in ws.iter_rows(min_row=2, values_only=True):
        if all(v is None for v in r):
            continue
        item = {}
        for i, key in enumerate(headers):
            if not key:
                continue
            val = r[i] if i < len(r) else None
            # Chuẩn hoá ngày
            if isinstance(val, datetime):
                val = val.date().isoformat()
            elif isinstance(val, date):
                val = val.isoformat()
            item[str(key)] = val
        rows.append(item)
    return rows

def _ensure_xlsx(file: UploadFile):
    if not (file.filename or "").lower().endswith(".xlsx"):
        raise HTTPException(status_code=400, detail="Chỉ nhận tệp .xlsx")

# =============================================
# POST /api/upload-sinh-vien
# Cột yêu cầu trong file: ma_so_sinh_vien, ho_ten, khoa_id, nganh_id
# Cột tùy chọn: lop, khoa_hoc, ngay_nhap_hoc (YYYY-MM-DD)
# =============================================
@router.post("/upload-sinh-vien")
async def upload_sinh_vien(
    file: UploadFile = File(...),
    pool: asyncpg.Pool = Depends(get_db_pool),
):
    _ensure_xlsx(file)
    content = await file.read()
    data = _xlsx_to_dicts(content)
    if not data:
        raise HTTPException(status_code=400, detail="File không có dữ liệu")

    async with pool.acquire() as conn:
        tr = conn.transaction()
        await tr.start()
        try:
            # Map nganh -> khoa để kiểm tra nhanh
            nganh_rows = await conn.fetch("SELECT id, khoa_id FROM nganh_hoc")
            nganh_khoa = {str(r["id"]): str(r["khoa_id"]) for r in nganh_rows}

            for sv in data:
                ma_so_sinh_vien = str(sv.get("ma_so_sinh_vien") or "").strip()
                ho_ten          = str(sv.get("ho_ten") or "").strip()
                lop             = sv.get("lop")
                khoa_id         = str(sv.get("khoa_id") or "").strip()
                nganh_id        = str(sv.get("nganh_id") or "").strip()
                khoa_hoc        = sv.get("khoa_hoc")
                ngay_nhap_hoc   = sv.get("ngay_nhap_hoc")

                if not (ma_so_sinh_vien and ho_ten and khoa_id and nganh_id):
                    raise HTTPException(status_code=400, detail=f"Dữ liệu thiếu cho SV: {ho_ten or ma_so_sinh_vien}")

                if nganh_khoa.get(nganh_id) != khoa_id:
                    raise HTTPException(status_code=400, detail=f"Ngành {nganh_id} không thuộc Khoa {khoa_id} (SV: {ho_ten})")

                # 1) tạo tài khoản
                tk = await conn.fetchrow(
                    """
                    INSERT INTO tai_khoan (ten_dang_nhap, mat_khau, loai_tai_khoan)
                    VALUES ($1, $2, 'sinh_vien')
                    RETURNING id
                    """,
                    ma_so_sinh_vien,
                    get_password_hash("12345"),
                )

                # 2) users (LIÊN KẾT tai_khoan_id — chắc chắn đúng schema)
                user = await conn.fetchrow(
                    "INSERT INTO users (ho_ten, tai_khoan_id) VALUES ($1, $2) RETURNING id",
                    ho_ten, tk["id"]
                )

                # 3) sinh_vien
                await conn.execute(
                    """
                    INSERT INTO sinh_vien (id, ma_so_sinh_vien, lop, khoa_id, nganh_id, khoa_hoc, ngay_nhap_hoc)
                    VALUES ($1,$2,$3,$4,$5,$6,$7)
                    """,
                    user["id"],
                    ma_so_sinh_vien,
                    lop,
                    khoa_id,
                    nganh_id,
                    khoa_hoc,
                    ngay_nhap_hoc,
                )

            await tr.commit()
            return {"message": "Upload và thêm sinh viên thành công", "count": len(data)}
        except asyncpg.UniqueViolationError as e:
            await tr.rollback()
            # Có thể do trùng mã SV hoặc username
            raise HTTPException(status_code=400, detail=f"Dữ liệu trùng lặp: {str(e)}")
        except HTTPException:
            await tr.rollback()
            raise
        except Exception as e:
            await tr.rollback()
            raise HTTPException(status_code=500, detail=f"Lỗi xử lý file Excel: {str(e)}")


# =============================================
# POST /api/upload-giang-vien
# Cột yêu cầu: ho_ten, khoa_id
# Cột tùy chọn: chuyen_mon, trinh_do, kinh_nghiem_giang_day
# (Giữ giống Node: không tạo tài khoản đăng nhập cho GV ở uploader này)
# =============================================
@router.post("/upload-giang-vien")
async def upload_giang_vien(
    file: UploadFile = File(...),
    pool: asyncpg.Pool = Depends(get_db_pool),
):
    _ensure_xlsx(file)
    content = await file.read()
    data = _xlsx_to_dicts(content)
    if not data:
        raise HTTPException(status_code=400, detail="File không có dữ liệu")

    async with pool.acquire() as conn:
        tr = conn.transaction()
        await tr.start()
        try:
            for gv in data:
                ho_ten  = str(gv.get("ho_ten") or "").strip()
                khoa_id = str(gv.get("khoa_id") or "").strip()
                chuyen_mon = gv.get("chuyen_mon")
                trinh_do = gv.get("trinh_do")
                kinh_nghiem_giang_day = gv.get("kinh_nghiem_giang_day")

                if not (ho_ten and khoa_id):
                    raise HTTPException(status_code=400, detail="Thiếu ho_ten hoặc khoa_id cho 1 dòng")

                user = await conn.fetchrow(
                    "INSERT INTO users (ho_ten) VALUES ($1) RETURNING id",
                    ho_ten
                )
                await conn.execute(
                    """
                    INSERT INTO giang_vien (id, khoa_id, chuyen_mon, trinh_do, kinh_nghiem_giang_day)
                    VALUES ($1,$2,$3,$4,$5)
                    """,
                    user["id"], khoa_id, chuyen_mon, trinh_do, kinh_nghiem_giang_day
                )
            await tr.commit()
            return {"message": "Upload và thêm giảng viên thành công", "count": len(data)}
        except HTTPException:
            await tr.rollback()
            raise
        except Exception as e:
            await tr.rollback()
            raise HTTPException(status_code=500, detail=f"Lỗi xử lý file Excel: {str(e)}")


# =============================================
# POST /api/upload-mon-hoc
# Cột yêu cầu: ma_mon, ten_mon, so_tin_chi, khoa_id
# Cột tùy chọn: loai_mon, la_mon_chung, thu_tu_hoc
# =============================================
@router.post("/upload-mon-hoc")
async def upload_mon_hoc(
    file: UploadFile = File(...),
    pool: asyncpg.Pool = Depends(get_db_pool),
):
    _ensure_xlsx(file)
    content = await file.read()
    data = _xlsx_to_dicts(content)
    if not data:
        raise HTTPException(status_code=400, detail="File không có dữ liệu")

    async with pool.acquire() as conn:
        tr = conn.transaction()
        await tr.start()
        try:
            for mh in data:
                ma_mon      = str(mh.get("ma_mon") or "").strip()
                ten_mon     = str(mh.get("ten_mon") or "").strip()
                so_tin_chi  = mh.get("so_tin_chi")
                khoa_id     = str(mh.get("khoa_id") or "").strip()
                loai_mon    = mh.get("loai_mon") or "chuyen_nganh"
                la_mon_chung= bool(mh.get("la_mon_chung") or False)
                thu_tu_hoc  = mh.get("thu_tu_hoc") or 1

                if not (ma_mon and ten_mon and so_tin_chi and khoa_id):
                    raise HTTPException(status_code=400, detail="Thiếu trường bắt buộc cho 1 dòng")

                await conn.execute(
                    """
                    INSERT INTO mon_hoc (ma_mon, ten_mon, so_tin_chi, khoa_id, loai_mon, la_mon_chung, thu_tu_hoc)
                    VALUES ($1,$2,$3,$4,$5,$6,$7)
                    """,
                    ma_mon, ten_mon, int(so_tin_chi), khoa_id, loai_mon, la_mon_chung, int(thu_tu_hoc)
                )
            await tr.commit()
            return {"message": "Upload và thêm môn học thành công", "count": len(data)}
        except asyncpg.UniqueViolationError as e:
            await tr.rollback()
            raise HTTPException(status_code=400, detail=f"Mã môn bị trùng: {str(e)}")
        except HTTPException:
            await tr.rollback()
            raise
        except Exception as e:
            await tr.rollback()
            raise HTTPException(status_code=500, detail=f"Lỗi xử lý file Excel: {str(e)}")
