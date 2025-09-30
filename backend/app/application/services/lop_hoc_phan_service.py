from typing import List

from app.application.unit_of_work import UnitOfWork
from app.domain.entities.models import LopHocPhan


class LopHocPhanService:
    def __init__(self, uow: UnitOfWork) -> None:
        self.uow = uow

    async def get_all(self) -> List[LopHocPhan]:
        return await self.uow.lop_hoc_phan_repo.get_all()