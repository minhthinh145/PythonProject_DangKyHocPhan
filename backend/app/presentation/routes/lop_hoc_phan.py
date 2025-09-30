from fastapi import APIRouter, Depends
from fastapi.encoders import jsonable_encoder

from app.presentation.deps import get_unit_of_work
from app.application.services.lop_hoc_phan_service import LopHocPhanService
from app.application.unit_of_work import UnitOfWork

router = APIRouter(prefix="/lop-hoc-phan", tags=["lop-hoc-phan"])


@router.get("/", summary="Lấy danh sách lớp học phần")
async def list_lop_hoc_phan(uow: UnitOfWork = Depends(get_unit_of_work)):
    service = LopHocPhanService(uow)
    data = await service.get_all()
    return jsonable_encoder(data)