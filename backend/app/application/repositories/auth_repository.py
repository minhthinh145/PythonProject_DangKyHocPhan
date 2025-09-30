from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.application.repositories.base_repository import BaseRepository
from app.domain.entities.models import SinhVien, TaiKhoan, Users


class AuthRepository(BaseRepository[Users]):
    def __init__(self, session: AsyncSession):
        super().__init__(session, Users)

    async def get_user_with_credentials(self, username: str) -> Optional[dict]:
        stmt = (
            select(
                Users,
                TaiKhoan.mat_khau.label("mat_khau"),
                TaiKhoan.loai_tai_khoan.label("loai_tai_khoan"),
                SinhVien.ma_so_sinh_vien.label("ma_so_sinh_vien"),
            )
            .join(TaiKhoan, Users.tai_khoan_id == TaiKhoan.id)
            .outerjoin(SinhVien, Users.id == SinhVien.id)
            .where(TaiKhoan.ten_dang_nhap == username, TaiKhoan.trang_thai_hoat_dong.is_(True))
        )

        result = await self.session.execute(stmt)
        row = result.first()
        if not row:
            return None

        row_mapping = row._mapping
        user_obj: Users = row_mapping[Users]
        user_data = {column.key: getattr(user_obj, column.key) for column in Users.__table__.columns}

        return {
            **user_data,
            "mat_khau": row_mapping["mat_khau"],
            "loai_tai_khoan": row_mapping["loai_tai_khoan"],
            "ma_so_sinh_vien": row_mapping["ma_so_sinh_vien"],
        }