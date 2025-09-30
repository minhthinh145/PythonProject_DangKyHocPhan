from fastapi import APIRouter, Depends, HTTPException
import asyncpg
from app.presentation.deps import get_db_pool, authorize, get_current_user

router = APIRouter(prefix="/giang-vien", tags=["giang-vien"])

@router.get("/mon-hoc/{monHocId}", dependencies=[Depends(authorize(["tro_ly_khoa"]))])
async def list_giang_vien_by_mon_hoc(
    monHocId: str,
    pool: asyncpg.Pool = Depends(get_db_pool),
    user=Depends(get_current_user),
):
    try:
        q = """
            SELECT gv.id, u.ho_ten
            FROM mon_hoc mh
            JOIN giang_vien gv ON mh.khoa_id = gv.khoa_id
            JOIN users u ON gv.id = u.id
            WHERE mh.id = $1
        """
        async with pool.acquire() as conn:
            rows = await conn.fetch(q, monHocId)
        return [dict(r) for r in rows]   # [{ id, ho_ten }]
    except Exception:
        raise HTTPException(status_code=500, detail="Internal server error")
