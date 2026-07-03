"""FastAPI 依赖注入"""

from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from wxai.core.security import decode_token
from wxai.db.session import get_db
from wxai.models.file import File
from wxai.models.user import User
from wxai.services.auth import AuthService

security = HTTPBearer()


async def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials, Depends(security)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> User:
    """获取当前用户依赖"""
    payload = decode_token(credentials.credentials)

    if not payload or payload.get("type") != "access":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="无效的访问令牌",
        )

    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="无效的访问令牌",
        )

    user = await AuthService.get_current_user(db, user_id)
    return user


async def get_current_active_user(
    current_user: Annotated[User, Depends(get_current_user)],
) -> User:
    """获取当前激活用户依赖"""
    if not current_user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="账户已被禁用",
        )
    return current_user


async def get_current_superuser(
    current_user: Annotated[User, Depends(get_current_user)],
) -> User:
    """获取当前超级用户依赖"""
    if not current_user.is_superuser:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="需要超级用户权限",
        )
    return current_user


async def require_permissions(*permissions: str):
    """权限检查依赖"""

    async def permission_checker(
        current_user: Annotated[User, Depends(get_current_active_user)],
    ) -> User:
        """检查用户权限"""
        if current_user.is_superuser:
            return current_user

        # 获取用户所有权限
        user_permissions = set()
        for role in current_user.roles:
            for permission in role.permissions:
                user_permissions.add(permission.code)

        # 检查是否拥有所需权限
        required_permissions = set(permissions)
        if not required_permissions.issubset(user_permissions):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"需要权限: {', '.join(required_permissions)}",
            )

        return current_user

    return permission_checker


async def check_file_access(
    file_id: str,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> File:
    """检查文件访问权限"""
    result = await db.execute(
        select(File).where(File.id == file_id, File.is_deleted == False)
    )
    file_record = result.scalar_one_or_none()

    if not file_record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="文件不存在",
        )

    # 超级用户可以访问所有文件
    if current_user.is_superuser:
        return file_record

    # 公开文件所有人可访问
    if file_record.is_public or file_record.access_level == "public":
        return file_record

    # 私有文件只有上传者可访问
    if file_record.access_level == "private":
        if file_record.uploaded_by != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="无权访问此文件",
            )

    # 受保护文件需要登录用户
    if file_record.access_level == "protected":
        # 已登录用户可访问
        pass

    return file_record
