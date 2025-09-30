from sqlalchemy.ext.asyncio import AsyncSession
from contextlib import asynccontextmanager
from typing import AsyncGenerator


from app.application.repositories.lop_hoc_phan_repository import LopHocPhanRepository


class UnitOfWork:
    """Unit of Work pattern - manages session and transaction"""

    def __init__(self, session: AsyncSession):
        self.session = session
        self.lop_hoc_phan_repo = LopHocPhanRepository(session)

    async def commit(self):
        await self.session.commit()

    async def rollback(self):
        await self.session.rollback()


@asynccontextmanager
async def get_uow(session: AsyncSession) -> AsyncGenerator[UnitOfWork, None]:
    uow = UnitOfWork(session)
    try:
        yield uow
        await uow.commit()
    except Exception:
        await uow.rollback()
        raise