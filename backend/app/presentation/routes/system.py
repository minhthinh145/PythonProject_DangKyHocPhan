from fastapi import APIRouter, Depends, HTTPException, status
import asyncpg
from app.presentation.deps import get_db_pool, get_current_user, authorize

# router cho /api/system/*
router_system = APIRouter(prefix="/system", tags=["system"])
router = router_system

@router_system.get("/phase")
async def get_phase(
    pool: asyncpg.Pool = Depends(get_db_pool),
    user=Depends(get_current_user),
):
    try:
        query = "SELECT * FROM he_thong ORDER BY created_at DESC LIMIT 1"
        async with pool.acquire() as conn:
            row = await conn.fetchrow(query)
        return dict(row) if row else {"trang_thai_phase": 5}
    except Exception as e:
        raise HTTPException(status_code=500, detail="Internal server error")

@router_system.put("/phase")
async def update_phase(
    payload: dict,
    pool: asyncpg.Pool = Depends(get_db_pool),
    user=Depends(authorize(["phong_dao_tao"])),
):
    try:
        phase = payload.get("phase")
        if not phase or not (1 <= int(phase) <= 5):
            raise HTTPException(status_code=400, detail="Invalid phase number")

        phase = int(phase)
        phase_names = {
            1: "Tiền ghi danh",
            2: "Ghi danh",
            3: "Sắp xếp thời khóa biểu",
            4: "Đăng ký học phần",
            5: "Bình thường",
        }
        query = """
            INSERT INTO he_thong (trang_thai_phase, ten_phase, ngay_bat_dau)
            VALUES ($1, $2, CURRENT_TIMESTAMP)
            RETURNING *
        """
        async with pool.acquire() as conn:
            row = await conn.fetchrow(query, phase, phase_names[phase])

        return {
            "message": "System phase updated successfully",
            "phase": dict(row) if row else None,
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail="Internal server error")

# router cho /api/metadata/*
router_metadata = APIRouter(prefix="/metadata", tags=["metadata"])

@router_metadata.get("/semesters")
async def get_semesters(
    pool: asyncpg.Pool = Depends(get_db_pool),
    user=Depends(authorize(["phong_dao_tao", "truong_khoa", "tro_ly_khoa", "sinh_vien"])),
):
    try:
        query = """
            SELECT
                hk.id AS hoc_ky_id,
                hk.ma_hoc_ky,
                hk.ten_hoc_ky,
                nk.id AS nien_khoa_id,
                nk.ten_nien_khoa,
                hk.trang_thai_hien_tai,
                hk.ngay_bat_dau,
                hk.ngay_ket_thuc
            FROM hoc_ky hk
            JOIN nien_khoa nk ON hk.id_nien_khoa = nk.id
            ORDER BY nk.ten_nien_khoa DESC, hk.ma_hoc_ky ASC
        """
        async with pool.acquire() as conn:
            rows = await conn.fetch(query)
        return [dict(r) for r in rows]
    except Exception:
        raise HTTPException(status_code=500, detail="Lỗi server nội bộ.")

@router_system.put("/set-current-semester")
async def set_current_semester(
    payload: dict,
    pool: asyncpg.Pool = Depends(get_db_pool),
    user=Depends(authorize(["phong_dao_tao"])),
):
    ma_hoc_ky = payload.get("ma_hoc_ky")
    ten_nien_khoa = payload.get("ten_nien_khoa")
    ngay_bat_dau = payload.get("ngay_bat_dau")
    ngay_ket_thuc = payload.get("ngay_ket_thuc")

    if not (ma_hoc_ky and ten_nien_khoa and ngay_bat_dau and ngay_ket_thuc):
        raise HTTPException(
            status_code=400,
            detail="Thiếu thông tin mã học kỳ, niên khóa hoặc ngày bắt đầu/kết thúc.",
        )

    async with pool.acquire() as conn:
        tr = conn.transaction()
        await tr.start()
        try:
            find_id_query = """
                SELECT hk.id
                FROM hoc_ky hk
                JOIN nien_khoa nk ON hk.id_nien_khoa = nk.id
                WHERE hk.ma_hoc_ky = $1 AND nk.ten_nien_khoa = $2
            """
            row = await conn.fetchrow(find_id_query, ma_hoc_ky, ten_nien_khoa)
            new_hk_id = row["id"] if row else None
            if not new_hk_id:
                raise HTTPException(
                    status_code=500,
                    detail=f"Học kỳ với mã {ma_hoc_ky} và niên khóa {ten_nien_khoa} không tồn tại.",
                )

            await conn.execute("UPDATE hoc_ky SET trang_thai_hien_tai = FALSE")
            update_query = """
                UPDATE hoc_ky
                SET trang_thai_hien_tai = TRUE,
                    ngay_bat_dau = $2,
                    ngay_ket_thuc = $3,
                    updated_at = NOW()
                WHERE id = $1
            """
            await conn.execute(update_query, new_hk_id, ngay_bat_dau, ngay_ket_thuc)
            await tr.commit()

            return {
                "message": f"Đã thiết lập Học kỳ {ma_hoc_ky} - Niên khóa {ten_nien_khoa} thành công.",
                "ngay_bat_dau": ngay_bat_dau,
                "ngay_ket_thuc": ngay_ket_thuc,
            }
        except HTTPException:
            await tr.rollback()
            raise
        except Exception as e:
            await tr.rollback()
            raise HTTPException(status_code=500, detail=str(e))

# route lẻ ở gốc /api/*
router_misc = APIRouter(tags=["system"])

@router_misc.get("/get-academic-terms")
async def get_academic_terms(
    pool: asyncpg.Pool = Depends(get_db_pool),
    user=Depends(get_current_user),
):
    try:
        nam_hoc_query = "SELECT DISTINCT ten_nien_khoa FROM nien_khoa ORDER BY ten_nien_khoa DESC"
        hoc_ky_query = "SELECT DISTINCT ma_hoc_ky FROM hoc_ky ORDER BY ma_hoc_ky ASC"

        async with pool.acquire() as conn:
            nam_rows = await conn.fetch(nam_hoc_query)
            hk_rows = await conn.fetch(hoc_ky_query)

        nam_list = [r["ten_nien_khoa"] for r in nam_rows]
        hk_list = [r["ma_hoc_ky"] for r in hk_rows]

        return {"success": True, "namHocList": nam_list, "hocKyList": hk_list}
    except Exception:
        return {"success": False, "message": "Internal server error"}

@router.post("/clean")
async def clean_system_data(
    pool: asyncpg.Pool = Depends(get_db_pool),
    current_user: dict = Depends(get_current_user),
):
    # Chỉ cho phép PĐT
    if current_user.get("loai_tai_khoan") != "phong_dao_tao":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Không có quyền")

    clean_sql = '''
        -- Xóa ghi danh của các học phần thỏa điều kiện
        DELETE FROM ghi_danh
        WHERE hoc_phan_id IN (
            SELECT hp.id
            FROM hoc_phan hp
            WHERE hp.trang_thai_mo = true
        );

        -- Xóa đề xuất học phần liên quan
        DELETE FROM de_xuat_hoc_phan
        WHERE mon_hoc_id IN (
            SELECT mh.id
            FROM hoc_phan hp
            JOIN mon_hoc mh ON hp.mon_hoc_id = mh.id
            WHERE hp.trang_thai_mo = true
        );

        -- Xóa học phần
        DELETE FROM hoc_phan
        WHERE trang_thai_mo = true;

        DELETE FROM payment_transactions;

        DO $$
        BEGIN
            -- Xóa dữ liệu liên quan đến lịch sử đăng ký
            DELETE FROM chi_tiet_lich_su_dang_ky;
            DELETE FROM lich_su_dang_ky;

            -- Xóa dữ liệu đăng ký học phần của sinh viên
            DELETE FROM dang_ky_hoc_phan;

            -- Xóa dữ liệu thời khóa biểu đã đăng ký của sinh viên và chi tiết
            DELETE FROM chi_tiet_thoi_khoa_bieu;
            DELETE FROM thoi_khoa_bieu;

            -- Xóa các lớp học phần
            DELETE FROM lop_hoc_phan;

            -- Xóa các đề xuất học phần
            DELETE FROM de_xuat_hoc_phan;
        END $$;

        CREATE OR REPLACE FUNCTION log_dang_ky_hoc_phan_action()
        RETURNS TRIGGER AS $$
        DECLARE
            v_id_hoc_ky UUID;
        BEGIN
            -- Lấy id_hoc_ky từ lop_hoc_phan mà sinh viên vừa đăng ký
            SELECT hp.id_hoc_ky INTO v_id_hoc_ky
            FROM lop_hoc_phan lhp
            JOIN hoc_phan hp ON lhp.hoc_phan_id = hp.id
            WHERE lhp.id = NEW.lop_hoc_phan_id;

            -- Chỉ chèn nếu id_hoc_ky hợp lệ
            IF v_id_hoc_ky IS NOT NULL THEN
                INSERT INTO lich_su_dang_ky(sinh_vien_id, id_hoc_ky)
                VALUES (NEW.sinh_vien_id, v_id_hoc_ky)
                ON CONFLICT (sinh_vien_id, id_hoc_ky) DO NOTHING;
            END IF;

            RETURN NEW;
        END;
        $$ LANGUAGE plpgsql;
    '''

    async with pool.acquire() as conn:
        async with conn.transaction():
            # Thực thi toàn bộ block SQL trong 1 transaction
            await conn.execute(clean_sql)

    return {
        "message": "Dữ liệu hệ thống đã được làm sạch và thiết lập lại thành công."
    }