# app/core/auth.py (đã tạo ở bước trước)
from fastapi import Depends, HTTPException, status
from typing import Iterable, Union, Callable
from app.core.security import get_current_user

RoleList = Union[str, Iterable[str]]

def require_roles(roles: RoleList) -> Callable:
    if isinstance(roles, str):
        roles_set = {roles}
    else:
        roles_set = set(roles)

    async def _dep(user = Depends(get_current_user)):
        loai = user.get("loai_tai_khoan")
        if loai not in roles_set:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Không có quyền truy cập",
            )
        return user
    return _dep
