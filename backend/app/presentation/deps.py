from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError
import asyncpg
from app.core.config import settings
from app.core.security import decode_token
from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession

from app.application.unit_of_work import UnitOfWork, get_uow
from app.infrastructure.databases.connection import get_session
from app.application.repositories.auth_repository import AuthRepository
from app.application.services.auth_service import AuthService

bearer_scheme = HTTPBearer(auto_error=False)

async def get_db_pool(request: Request) -> asyncpg.Pool:
    pool = getattr(request.app.state, "dbpool", None)
    if pool is None:
        raise HTTPException(500, "DB pool not initialized")
    return pool

async def get_current_user(
    request: Request,
    creds: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    pool: asyncpg.Pool = Depends(get_db_pool),
):
    if not creds:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Access token required")

    token = creds.credentials
    try:
        payload = decode_token(token)
        user_id = payload.get("userId")
        if not user_id:
            raise HTTPException(status_code=401, detail="Invalid token")
    except JWTError:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Invalid token")

    # Chuẩn bị tham số theo kiểu phù hợp (UUID hoặc int)
    param = user_id
    try:
        # nếu là UUID string -> chuyển sang UUID object cho asyncpg
        param = UUID(str(user_id))
    except Exception:
        # nếu là số -> chuyển int, nếu không thì để nguyên (string)
        if str(user_id).isdigit():
            param = int(user_id)

    query = """
        SELECT u.*, tk.loai_tai_khoan
        FROM users u
        JOIN tai_khoan tk ON u.tai_khoan_id = tk.id
        WHERE u.id = $1 AND tk.trang_thai_hoat_dong = true
    """
    async with pool.acquire() as conn:
        row = await conn.fetchrow(query, param)

    if not row:
        raise HTTPException(status_code=401, detail="Invalid token")

    user = dict(row)
    request.state.user = user
    return user

def authorize(roles: list[str]):
    async def _authorize(user=Depends(get_current_user)):
        if user.get("loai_tai_khoan") not in roles:
            raise HTTPException(status_code=403, detail="Insufficient permissions")
        return user
    return _authorize

async def get_unit_of_work(
    session: AsyncSession = Depends(get_session),
) -> UnitOfWork:
    async with get_uow(session) as uow:
        yield uow

async def get_auth_repository(session: AsyncSession = Depends(get_session)) -> AuthRepository:
    return AuthRepository(session)


async def get_auth_service(repository: AuthRepository = Depends(get_auth_repository)) -> AuthService:
    return AuthService(repository)
