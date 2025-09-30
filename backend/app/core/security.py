# app/core/security.py
from __future__ import annotations

import os
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional

import bcrypt
import jwt  # PyJWT
from jwt import ExpiredSignatureError, InvalidTokenError

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

# Nếu bạn đang dùng asyncpg cho DB pool
# (file này KHÔNG tạo pool, chỉ gọi getter để tránh vòng lặp import)
from app.core.db import get_pool  # async def get_pool() -> asyncpg.Pool
# -----------------------------
# Cấu hình JWT
# -----------------------------
SECRET_KEY: str = os.getenv("JWT_SECRET", "devsecret")
ALGORITHM: str = os.getenv("JWT_ALGORITHM", "HS256")
ACCESS_TOKEN_EXPIRE_MINUTES: int = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "60"))

# -----------------------------
# Password helpers
# -----------------------------
def get_password_hash(password: str) -> str:
    """
    Hash mật khẩu với bcrypt. Trả về str (utf-8).
    """
    if not isinstance(password, str):
        raise TypeError("password must be a string")
    hashed = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt())
    return hashed.decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    Kiểm tra mật khẩu thường với hash (bcrypt).
    """
    if not (isinstance(plain_password, str) and isinstance(hashed_password, str)):
        return False
    try:
        return bcrypt.checkpw(
            plain_password.encode("utf-8"), hashed_password.encode("utf-8")
        )
    except Exception:
        return False

# -----------------------------
# JWT helpers
# -----------------------------
def create_access_token(data: Dict[str, Any], expires_delta: Optional[timedelta] = None) -> str:
    """
    Tạo JWT access token từ payload `data`.
    Mặc định hết hạn sau ACCESS_TOKEN_EXPIRE_MINUTES.
    """
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + (
        expires_delta or timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    to_encode.update({"exp": expire})
    token = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return token


def decode_token(token: str) -> Dict[str, Any]:
    """
    Giải mã JWT. Ném HTTPException 401 nếu không hợp lệ.
    """
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return payload  # dict
    except ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token has expired",
            headers={"WWW-Authenticate": "Bearer"},
        )
    except InvalidTokenError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token",
            headers={"WWW-Authenticate": "Bearer"},
        )

# -----------------------------
# (Tùy chọn) get_current_user để tương thích ngược
# Nếu code cũ có: from app.core.security import get_current_user
# Bạn vẫn có thể dùng dependency này.
# Khuyến nghị mới: để logic này trong app.api.deps, nhưng giữ ở đây cho tiện.
# -----------------------------
_bearer_scheme = HTTPBearer(auto_error=True)

async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(_bearer_scheme),
    pool = Depends(get_pool),
) -> Dict[str, Any]:
    """
    Lấy user từ JWT Bearer token, query DB để lấy role, tai_khoan_id, v.v.
    Trả về dict như: {id, ho_ten, tai_khoan_id, loai_tai_khoan}
    """
    payload = decode_token(credentials.credentials)

    # Chấp nhận nhiều key phổ biến cho "user id"
    user_id = payload.get("sub") or payload.get("user_id") or payload.get("id")
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token payload"
        )

    row = await pool.fetchrow(
        """
        SELECT u.id, u.ho_ten, u.tai_khoan_id, tk.loai_tai_khoan
        FROM users u
        JOIN tai_khoan tk ON tk.id = u.tai_khoan_id
        WHERE u.id = $1
        """,
        user_id,
    )
    if not row:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found"
        )

    return dict(row)
