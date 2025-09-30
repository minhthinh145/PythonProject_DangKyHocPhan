from fastapi import APIRouter, Depends, HTTPException, status, Request
from pydantic import BaseModel
import asyncpg

from app.api.deps import get_db_pool, get_current_user
from app.core.security import verify_password, create_access_token

router = APIRouter(prefix="/auth", tags=["auth"])


class LoginInput(BaseModel):
    tenDangNhap: str
    matKhau: str


@router.post("/login")
async def login(payload: LoginInput, pool: asyncpg.Pool = Depends(get_db_pool)):
    # SQL bám sát server.js
    query = """
        SELECT 
          u.*,
          tk.mat_khau,
          tk.loai_tai_khoan,
          sv.ma_so_sinh_vien
        FROM users u
        JOIN tai_khoan tk 
          ON u.tai_khoan_id = tk.id
        LEFT JOIN sinh_vien sv
          ON u.id = sv.id
        WHERE tk.ten_dang_nhap = $1
          AND tk.trang_thai_hoat_dong = true
    """
    async with pool.acquire() as conn:
        row = await conn.fetchrow(query, payload.tenDangNhap)

    if not row:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Tài khoản hoặc mật khẩu không đúng!",
        )

    user = dict(row)
    hashed = user.get("mat_khau") or ""
    if not verify_password(payload.matKhau, hashed):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Tài khoản hoặc mật khẩu không đúng!",
        )

    token = create_access_token(user_id=user["id"], user_type=user.get("loai_tai_khoan"))

    # loại bỏ mật khẩu trước khi trả về
    if "mat_khau" in user:
        del user["mat_khau"]

    return {
        "message": "Login successful",
        "token": token,
        "user": user,
    }


@router.get("/me")
async def me(user=Depends(get_current_user)):
    # tương đương app.get("/api/auth/me", authenticateToken, ...)
    return {"user": user}

# ==== Đổi mật khẩu ====
class ChangePasswordRequest(BaseModel):
    oldPassword: str
    newPassword: str
    confirmNewPassword: str

@router.put("/auth/change-password")
async def change_password(
    body: ChangePasswordRequest,
    pool: asyncpg.Pool = Depends(get_db_pool),
    current_user: dict = Depends(get_current_user),  # đã xác thực
):
    # 1) Validate input
    if not body.oldPassword or not body.newPassword or not body.confirmNewPassword:
        raise HTTPException(status_code=400, detail="Vui lòng nhập đủ thông tin")

    if body.newPassword != body.confirmNewPassword:
        raise HTTPException(
            status_code=400, detail="Mật khẩu mới và xác nhận không khớp"
        )

    async with pool.acquire() as conn:
        # Lấy tai_khoan_id (ưu tiên từ current_user, fallback query khi thiếu)
        tk_id = current_user.get("tai_khoan_id")
        if not tk_id:
            row = await conn.fetchrow(
                "SELECT tai_khoan_id FROM users WHERE id = $1", current_user["id"]
            )
            if not row:
                raise HTTPException(status_code=404, detail="Không tìm thấy tài khoản")
            tk_id = row["tai_khoan_id"]

        # 2) Lấy hash mật khẩu hiện tại
        row = await conn.fetchrow(
            "SELECT mat_khau FROM tai_khoan WHERE id = $1", tk_id
        )
        if not row:
            raise HTTPException(status_code=404, detail="Không tìm thấy tài khoản")

        current_hashed = row["mat_khau"]

        # 3) So khớp mật khẩu cũ
        if not verify_password(body.oldPassword, current_hashed):
            raise HTTPException(status_code=401, detail="Mật khẩu cũ không đúng")

        # 4) Hash & cập nhật mật khẩu mới
        new_hashed = get_password_hash(body.newPassword)
        await conn.execute(
            "UPDATE tai_khoan SET mat_khau = $1 WHERE id = $2",
            new_hashed,
            tk_id,
        )

    return {"message": "Đổi mật khẩu thành công"}
