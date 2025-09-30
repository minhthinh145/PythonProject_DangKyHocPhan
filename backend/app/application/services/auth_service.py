from typing import Any, Dict

from fastapi import HTTPException, status

from app.application.repositories.auth_repository import AuthRepository
from app.core.security import create_access_token, verify_password


class AuthService:
    def __init__(self, repository: AuthRepository):
        self.repository = repository

    async def login(self, username: str, password: str):
        user = await self.repository.get_user_with_credentials(username)
        if not user or not verify_password(password, user.get("mat_khau") or ""):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Tài khoản hoặc mật khẩu không đúng!",
            )

        token = create_access_token(
            user_id=user["id"],
            user_type=user.get("loai_tai_khoan"),
        )
        sanitized_user = {k: v for k, v in user.items() if k != "mat_khau"}

        return {
            "message": "Login successful",
            "token": token,
            "user": sanitized_user,
        }