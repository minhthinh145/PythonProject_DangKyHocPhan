from sqlalchemy.ext.asyncio import AsyncSession
from app.domain.entities.models import LopHocPhan
from app.application.repositories.base_repository import BaseRepository

class LopHocPhanRepository(BaseRepository[LopHocPhan]):
    def __init__(self, session : AsyncSession) -> None:
        super().__init__(session, LopHocPhan)