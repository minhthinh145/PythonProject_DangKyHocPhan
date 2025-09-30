# app/api/routes/pdt_stats.py
from fastapi import APIRouter, Depends, HTTPException, Query
from typing import Optional, List, Any, Dict
from uuid import UUID
import os

# tuỳ theo dự án của bạn, sửa import pool / auth cho đúng
from app.core.auth import require_roles
from app.core.db import get_pool  # Thay đổi import này

router = APIRouter(prefix="/api/pdt/stats", tags=["PĐT - Stats"])

# cấu hình: học phí trên 1 tín chỉ
TUITION_PER_CREDIT = int(os.getenv("TUITION_PER_CREDIT", "1000"))


# ===============================
# GET /api/pdt/stats/core?hkId=<UUID>
# ===============================
@router.get("/core")
async def stats_core(
    hkId: UUID = Query(..., description="ID học kỳ"),
    user=Depends(require_roles(["phong_dao_tao"])),
    pool=Depends(get_pool),  # Thêm dependency này
):
    # meta kỳ (để map qua hoc_phi nếu có)
    meta_sql = """
        SELECT hk.ma_hoc_ky, hk.ten_hoc_ky, nk.ten_nien_khoa
        FROM hoc_ky hk JOIN nien_khoa nk ON nk.id = hk.id_nien_khoa
        WHERE hk.id = $1::uuid
    """
    meta = await pool.fetchrow(meta_sql, str(hkId))
    if not meta:
        raise HTTPException(status_code=404, detail="Học kỳ không tồn tại")

    ma_hoc_ky = meta["ma_hoc_ky"]
    ten_hoc_ky = meta["ten_hoc_ky"]
    ten_nien_khoa = meta["ten_nien_khoa"]

    q = """
      WITH hp AS (
        SELECT id FROM hoc_phan WHERE id_hoc_ky = $1::uuid
      ),
      lhp AS (
        SELECT * FROM lop_hoc_phan WHERE hoc_phan_id IN (SELECT id FROM hp)
      ),
      dkhp AS (
        SELECT d.*
        FROM dang_ky_hoc_phan d
        JOIN lhp ON lhp.id = d.lop_hoc_phan_id
        WHERE d.trang_thai = 'da_dang_ky'
      ),
      proposals AS (
        SELECT trang_thai, COUNT(*) cnt
        FROM de_xuat_hoc_phan
        WHERE id_hoc_ky = $1::uuid
        GROUP BY trang_thai
      ),
      pay AS (
        SELECT status, COALESCE(SUM(amount),0)::numeric amount, COUNT(*) cnt
        FROM payment_transactions
        WHERE hoc_ky_id = $1::uuid
        GROUP BY status
      ),
      hp_sum AS (
        SELECT COALESCE(SUM(tong_hoc_phi),0)::numeric AS expected
        FROM hoc_phi
        WHERE hoc_ky = $2 AND nam_hoc = $3
      )
      SELECT
        (SELECT COUNT(*) FROM lhp)                                        AS so_lop_mo,
        (SELECT COALESCE(SUM(so_luong_toi_da),0) FROM lhp)                AS tong_suc_chua,
        (SELECT COALESCE(SUM(so_luong_hien_tai),0) FROM lhp)              AS tong_sv_trong_lop,
        (SELECT COUNT(DISTINCT sinh_vien_id) FROM dkhp)                   AS so_sv_da_dk,
        (SELECT COUNT(*) FROM dang_ky_hoc_phan d 
           JOIN lhp ON lhp.id = d.lop_hoc_phan_id
         WHERE d.co_xung_dot = TRUE AND d.trang_thai='da_dang_ky')        AS so_xung_dot,
        COALESCE((SELECT cnt FROM proposals WHERE trang_thai='cho_duyet'),0) AS de_xuat_cho_duyet,
        COALESCE((SELECT amount FROM pay WHERE status='paid'),0)          AS da_thu,
        (SELECT expected FROM hp_sum)                                     AS phai_thu
    """
    row = await pool.fetchrow(q, str(hkId), ma_hoc_ky, ten_nien_khoa)
    row = dict(row) if row else {}

    tong_suc_chua = int(row.get("tong_suc_chua") or 0)
    tong_trong_lop = int(row.get("tong_sv_trong_lop") or 0)
    fill_rate = (tong_trong_lop / tong_suc_chua * 100) if tong_suc_chua > 0 else 0.0

    phai_thu = float(row.get("phai_thu") or 0)
    da_thu = float(row.get("da_thu") or 0)
    thu_rate = (da_thu / phai_thu * 100) if phai_thu > 0 else 0.0

    return {
        "ky": {"hoc_ky": ten_hoc_ky, "nien_khoa": ten_nien_khoa},
        "so_lop_mo": int(row.get("so_lop_mo") or 0),
        "ti_le_lap_day_pct": round(fill_rate, 1),
        "so_sv_da_dang_ky": int(row.get("so_sv_da_dk") or 0),
        "so_xung_dot_tkb": int(row.get("so_xung_dot") or 0),
        "de_xuat_cho_duyet": int(row.get("de_xuat_cho_duyet") or 0),
        "hoc_phi": {
            "phai_thu": phai_thu,
            "da_thu": da_thu,
            "ti_le_thu_pct": round(thu_rate, 1),
        },
    }


# ===============================
# GET /api/pdt/stats/classes-actions?hkId=<UUID>&limit=10
# ===============================
@router.get("/classes-actions")
async def stats_classes_actions(
    hkId: UUID = Query(...),
    limit: int = Query(10, ge=1, le=100),
    user=Depends(require_roles(["phong_dao_tao"])),
):
    q = """
      SELECT 
        l.id AS lop_id,
        l.ma_lop,
        l.so_luong_hien_tai,
        l.so_luong_toi_da,
        CASE WHEN l.so_luong_toi_da>0 
             THEN ROUND(l.so_luong_hien_tai::numeric*100/l.so_luong_toi_da,1)
             ELSE 0 END AS fill_percent,
        mh.ma_mon, mh.ten_mon,
        k.ten_khoa,
        u.ho_ten AS giang_vien
      FROM lop_hoc_phan l
      JOIN hoc_phan h ON h.id = l.hoc_phan_id
      JOIN mon_hoc mh ON mh.id = h.mon_hoc_id
      JOIN khoa k ON k.id = mh.khoa_id
      LEFT JOIN giang_vien gv ON gv.id = l.giang_vien_id
      LEFT JOIN users u ON u.id = gv.id
      WHERE h.id_hoc_ky = $1::uuid
    """
    rows = await pool.fetch(q, str(hkId))
    rows = [dict(r) for r in rows]

    def num(x: Any) -> float:
        try:
            return float(x or 0)
        except Exception:
            return 0.0

    overloaded = (
        sorted([r for r in rows if num(r["fill_percent"]) >= 95.0],
               key=lambda x: num(x["fill_percent"]),
               reverse=True)[: limit]
    )
    underfilled = (
        sorted([r for r in rows if num(r["fill_percent"]) <= 30.0],
               key=lambda x: num(x["fill_percent"]))[: limit]
    )
    return {"overloaded": overloaded, "underfilled": underfilled}


# ===============================
# GET /api/pdt/stats/enrollment-by-student-faculty?hkId=<UUID>
# ===============================
@router.get("/enrollment-by-student-faculty")
async def enrollment_by_student_faculty(
    hkId: UUID = Query(...),
    user=Depends(require_roles(["phong_dao_tao"])),
):
    q = """
      SELECT 
        k.id AS khoa_id,
        k.ten_khoa,
        COUNT(*) FILTER (WHERE d.trang_thai='da_dang_ky')           AS luot_dang_ky,
        COUNT(DISTINCT d.sinh_vien_id) FILTER (WHERE d.trang_thai='da_dang_ky') AS so_sv
      FROM dang_ky_hoc_phan d
      JOIN sinh_vien sv ON sv.id = d.sinh_vien_id
      JOIN khoa k ON k.id = sv.khoa_id
      JOIN lop_hoc_phan l ON l.id = d.lop_hoc_phan_id
      JOIN hoc_phan h ON h.id = l.hoc_phan_id
      WHERE h.id_hoc_ky = $1::uuid
      GROUP BY k.id, k.ten_khoa
      ORDER BY so_sv DESC, luot_dang_ky DESC, k.ten_khoa
    """
    rows = await pool.fetch(q, str(hkId))
    return [dict(r) for r in rows]


# ===============================
# GET /api/pdt/stats/teacher-load?hkId=<UUID>&limit=8
# ===============================
@router.get("/teacher-load")
async def teacher_load(
    hkId: UUID = Query(...),
    limit: int = Query(8, ge=1, le=100),
    user=Depends(require_roles(["phong_dao_tao"])),
):
    q = """
      SELECT 
        gv.id AS giang_vien_id,
        COALESCE(u.ho_ten, 'Chưa phân công') AS ten_giang_vien,
        k.ten_khoa,
        COUNT(DISTINCT l.id) AS so_lop,
        COALESCE(SUM(l.so_luong_hien_tai),0) AS tong_sv
      FROM lop_hoc_phan l
      JOIN hoc_phan h ON h.id = l.hoc_phan_id
      LEFT JOIN giang_vien gv ON gv.id = l.giang_vien_id
      LEFT JOIN users u ON u.id = gv.id
      LEFT JOIN khoa k ON k.id = gv.khoa_id
      WHERE h.id_hoc_ky = $1::uuid
      GROUP BY gv.id, u.ho_ten, k.ten_khoa
    """
    rows = [dict(r) for r in await pool.fetch(q, str(hkId))]

    busiest = sorted(
        rows,
        key=lambda x: (int(x["tong_sv"] or 0), int(x["so_lop"] or 0)),
        reverse=True,
    )[: limit]

    lightest = sorted(
        rows,
        key=lambda x: (int(x["tong_sv"] or 0), int(x["so_lop"] or 0)),
    )[: limit]

    return {"busiest": busiest, "lightest": lightest}


# ===============================
# GET /api/pdt/stats/faculty-headcount
# ===============================
@router.get("/faculty-headcount")
async def faculty_headcount(
    hkId: Optional[UUID] = Query(None),
    activeOnly: Optional[str] = Query(None),
    user=Depends(require_roles(["phong_dao_tao"])),
):
    only_active = str(activeOnly).lower() in ("1", "true")

    if hkId:
        per_fac_q = f"""
          WITH sv AS (
            SELECT khoa_id, COUNT(*) AS so_sv
            FROM sinh_vien
            GROUP BY khoa_id
          ),
          gv AS (
            SELECT khoa_id, COUNT(*) AS so_gv
            FROM giang_vien
            GROUP BY khoa_id
          ),
          mh AS (
            SELECT khoa_id, COUNT(*) AS so_mon
            FROM mon_hoc
            GROUP BY khoa_id
          ),
          reg AS (
            SELECT sv.khoa_id, COUNT(DISTINCT d.sinh_vien_id) AS sv_da_dang_ky_hk
            FROM dang_ky_hoc_phan d
            JOIN lop_hoc_phan l ON l.id = d.lop_hoc_phan_id
            JOIN hoc_phan h ON h.id = l.hoc_phan_id
            JOIN sinh_vien sv ON sv.id = d.sinh_vien_id
            WHERE d.trang_thai = 'da_dang_ky' AND h.id_hoc_ky = $1::uuid
            GROUP BY sv.khoa_id
          )
          SELECT
            k.id AS khoa_id, k.ma_khoa, k.ten_khoa, k.trang_thai_hoat_dong,
            COALESCE(sv.so_sv, 0)  AS so_sv,
            COALESCE(gv.so_gv, 0)  AS so_gv,
            COALESCE(mh.so_mon, 0) AS so_mon,
            COALESCE(reg.sv_da_dang_ky_hk, 0) AS sv_da_dang_ky_hk
          FROM khoa k
          LEFT JOIN sv  ON sv.khoa_id  = k.id
          LEFT JOIN gv  ON gv.khoa_id  = k.id
          LEFT JOIN mh  ON mh.khoa_id  = k.id
          LEFT JOIN reg ON reg.khoa_id = k.id
          {"WHERE k.trang_thai_hoat_dong = TRUE" if only_active else ""}
          ORDER BY k.ten_khoa;
        """
        per_rows = [dict(r) for r in await pool.fetch(per_fac_q, str(hkId))]

        totals_q = """
          SELECT
            (SELECT COUNT(*) FROM sinh_vien) AS tong_sv,
            (SELECT COUNT(*) FROM giang_vien) AS tong_gv,
            (SELECT COUNT(*) FROM mon_hoc)    AS tong_mon,
            (SELECT COUNT(DISTINCT d.sinh_vien_id)
               FROM dang_ky_hoc_phan d
               JOIN lop_hoc_phan l ON l.id = d.lop_hoc_phan_id
               JOIN hoc_phan h ON h.id = l.hoc_phan_id
               WHERE d.trang_thai='da_dang_ky' AND h.id_hoc_ky = $1::uuid
            ) AS tong_sv_da_dang_ky_hk
        """
        tot = await pool.fetchrow(totals_q, str(hkId))
        return {
            "meta": {"hkId": str(hkId), "onlyActive": only_active},
            "per_faculty": per_rows,
            "totals": {
                "tong_sv": int(tot["tong_sv"] or 0),
                "tong_gv": int(tot["tong_gv"] or 0),
                "tong_mon": int(tot["tong_mon"] or 0),
                "tong_sv_da_dang_ky_hk": int(tot["tong_sv_da_dang_ky_hk"] or 0),
            },
        }

    # không có hkId
    per_fac_q = f"""
      WITH sv AS (
        SELECT khoa_id, COUNT(*) AS so_sv
        FROM sinh_vien
        GROUP BY khoa_id
      ),
      gv AS (
        SELECT khoa_id, COUNT(*) AS so_gv
        FROM giang_vien
        GROUP BY khoa_id
      ),
      mh AS (
        SELECT khoa_id, COUNT(*) AS so_mon
        FROM mon_hoc
        GROUP BY khoa_id
      )
      SELECT
        k.id AS khoa_id, k.ma_khoa, k.ten_khoa, k.trang_thai_hoat_dong,
        COALESCE(sv.so_sv, 0)  AS so_sv,
        COALESCE(gv.so_gv, 0)  AS so_gv,
        COALESCE(mh.so_mon, 0) AS so_mon
      FROM khoa k
      LEFT JOIN sv ON sv.khoa_id = k.id
      LEFT JOIN gv ON gv.khoa_id = k.id
      LEFT JOIN mh ON mh.khoa_id = k.id
      {"WHERE k.trang_thai_hoat_dong = TRUE" if only_active else ""}
      ORDER BY k.ten_khoa;
    """
    per_rows = [dict(r) for r in await pool.fetch(per_fac_q)]

    totals_q = """
      SELECT
        (SELECT COUNT(*) FROM sinh_vien) AS tong_sv,
        (SELECT COUNT(*) FROM giang_vien) AS tong_gv,
        (SELECT COUNT(*) FROM mon_hoc)    AS tong_mon
    """
    tot = await pool.fetchrow(totals_q)
    return {
        "meta": {"hkId": None, "onlyActive": only_active},
        "per_faculty": per_rows,
        "totals": {
            "tong_sv": int(tot["tong_sv"] or 0),
            "tong_gv": int(tot["tong_gv"] or 0),
            "tong_mon": int(tot["tong_mon"] or 0),
        },
    }


# ===============================
# GET /api/pdt/stats/payments?hkId=<UUID>
# ===============================
@router.get("/payments")
async def stats_payments(
    hkId: UUID = Query(...),
    user=Depends(require_roles(["phong_dao_tao"])),
):
    credits_q = """
        SELECT COALESCE(SUM(mh.so_tin_chi),0)::numeric AS tong_tc
        FROM dang_ky_hoc_phan d
        JOIN lop_hoc_phan l ON l.id = d.lop_hoc_phan_id
        JOIN hoc_phan h ON h.id = l.hoc_phan_id
        JOIN mon_hoc mh ON mh.id = h.mon_hoc_id
        WHERE d.trang_thai='da_dang_ky' AND h.id_hoc_ky = $1::uuid
    """
    r_credits = await pool.fetchrow(credits_q, str(hkId))
    tong_tc = float(r_credits["tong_tc"] or 0)
    phai_thu = tong_tc * TUITION_PER_CREDIT

    paid_q = """
        SELECT COALESCE(SUM(amount),0)::numeric AS da_thu
        FROM payment_transactions
        WHERE hoc_ky_id = $1::uuid AND status = 'paid'
    """
    r_paid = await pool.fetchrow(paid_q, str(hkId))
    da_thu = float(r_paid["da_thu"] or 0)

    by_fac_q = """
        SELECT k.id AS khoa_id, k.ten_khoa, COALESCE(SUM(pt.amount),0)::numeric AS da_thu
        FROM payment_transactions pt
        JOIN sinh_vien sv ON sv.id = pt.sinh_vien_id
        JOIN khoa k ON k.id = sv.khoa_id
        WHERE pt.hoc_ky_id = $1::uuid AND pt.status = 'paid'
        GROUP BY k.id, k.ten_khoa
        ORDER BY da_thu DESC, k.ten_khoa
    """
    rows = [dict(r) for r in await pool.fetch(by_fac_q, str(hkId))]
    ti_le_thu_pct = round((da_thu * 100 / phai_thu), 2) if phai_thu > 0 else 0.0

    return {
        "phai_thu": phai_thu,
        "da_thu": da_thu,
        "ti_le_thu_pct": ti_le_thu_pct,
        "theo_khoa": [
            {"khoa_id": r["khoa_id"], "ten_khoa": r["ten_khoa"], "da_thu": float(r["da_thu"] or 0)}
            for r in rows
        ],
    }


# ===============================
# GET /api/pdt/stats/subjects-demand?hkId=<UUID>&limit=10
# ===============================
@router.get("/subjects-demand")
async def subjects_demand(
    hkId: UUID = Query(...),
    limit: int = Query(10, ge=1, le=100),
    user=Depends(require_roles(["phong_dao_tao"])),
):
    q = """
      SELECT 
        mh.id AS mon_hoc_id,
        mh.ma_mon, mh.ten_mon, mh.so_tin_chi,
        k.ten_khoa,
        COUNT(DISTINCT l.id) AS so_lop_mo,
        COALESCE(SUM(l.so_luong_toi_da),0) AS tong_suc_chua,
        COALESCE(SUM(l.so_luong_hien_tai),0) AS tong_dang_ky
      FROM lop_hoc_phan l
      JOIN hoc_phan h ON h.id = l.hoc_phan_id
      JOIN mon_hoc mh ON mh.id = h.mon_hoc_id
      JOIN khoa k ON k.id = mh.khoa_id
      WHERE h.id_hoc_ky = $1::uuid
      GROUP BY mh.id, mh.ma_mon, mh.ten_mon, mh.so_tin_chi, k.ten_khoa
    """
    rows = [dict(r) for r in await pool.fetch(q, str(hkId))]

    def _calc(x: Dict[str, Any]) -> Dict[str, Any]:
        capacity = int(x.get("tong_suc_chua") or 0)
        enrolled = int(x.get("tong_dang_ky") or 0)
        return {
            **x,
            "tong_suc_chua": capacity,
            "tong_dang_ky": enrolled,
            "thieu": max(0, enrolled - capacity),
            "du": max(0, capacity - enrolled),
        }

    mapped = [_calc(x) for x in rows]
    shortage = sorted([r for r in mapped if r["thieu"] > 0], key=lambda x: x["thieu"], reverse=True)[: limit]
    surplus = sorted([r for r in mapped if r["du"] > 0], key=lambda x: x["du"], reverse=True)[: limit]
    return {"shortage": shortage, "surplus": surplus}
