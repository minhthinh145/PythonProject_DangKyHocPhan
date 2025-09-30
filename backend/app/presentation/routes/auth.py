from fastapi import APIRouter, Depends
from pydantic import BaseModel

from app.application.services.auth_service import AuthService
from app.presentation.deps import get_auth_service, get_current_user

router = APIRouter(prefix="/auth", tags=["Authentication"])


class LoginInput(BaseModel):
    tenDangNhap: str
    matKhau: str


class LoginResponse(BaseModel):
    message: str
    token: str
    user: dict


@router.post("/login", response_model=LoginResponse)
async def login(
    payload: LoginInput,
    auth_service: AuthService = Depends(get_auth_service)
):
    """Đăng nhập và trả về JWT token"""
    return await auth_service.login(payload.tenDangNhap, payload.matKhau)


@router.post("/logout")
async def logout():
    """Đăng xuất (client xóa token)"""
    return {"message": "Logout successful"}


@router.get("/me")
async def get_current_user_info(
    current_user: dict = Depends(get_current_user)
):
    """Lấy thông tin user hiện tại từ token"""
    return {"user": current_user}