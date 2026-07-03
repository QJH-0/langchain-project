"""用户管理 API 端点"""

from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from wxai.core.deps import get_current_superuser
from wxai.db.session import get_db
from wxai.models.user import User
from wxai.schemas.user import UserCreate, UserResponse, UserUpdate, UserWithRolesResponse
from wxai.services.user import UserService

router = APIRouter()


@router.get("", response_model=list[UserWithRolesResponse], tags=["Users"])
async def get_users(
    skip: Annotated[int, Query(0, ge=0)] = 0,
    limit: Annotated[int, Query(100, ge=1, le=100)] = 100,
    is_active: bool | None = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_superuser),
) -> list[UserWithRolesResponse]:
    """获取用户列表（超级用户）"""
    return await UserService.get_users(db, skip, limit, is_active)


@router.get("/{user_id}", response_model=UserWithRolesResponse, tags=["Users"])
async def get_user(
    user_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_superuser),
) -> UserWithRolesResponse:
    """获取用户详情（超级用户）"""
    return await UserService.get_user(db, user_id)


@router.post("", response_model=UserResponse, tags=["Users"])
async def create_user(
    user_data: UserCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_superuser),
) -> UserResponse:
    """创建用户（超级用户）"""
    return await UserService.create_user(db, user_data)


@router.put("/{user_id}", response_model=UserResponse, tags=["Users"])
async def update_user(
    user_id: str,
    user_data: UserUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_superuser),
) -> UserResponse:
    """更新用户（超级用户）"""
    return await UserService.update_user(db, user_id, user_data)


@router.delete("/{user_id}", tags=["Users"])
async def delete_user(
    user_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_superuser),
) -> dict[str, str]:
    """删除用户（超级用户）"""
    await UserService.delete_user(db, user_id)
    return {"message": "用户删除成功"}


@router.post("/{user_id}/roles/{role_id}", response_model=UserWithRolesResponse, tags=["Users"])
async def assign_role(
    user_id: str,
    role_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_superuser),
) -> UserWithRolesResponse:
    """为用户分配角色（超级用户）"""
    return await UserService.assign_role(db, user_id, role_id)


@router.delete("/{user_id}/roles/{role_id}", response_model=UserWithRolesResponse, tags=["Users"])
async def remove_role(
    user_id: str,
    role_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_superuser),
) -> UserWithRolesResponse:
    """移除用户角色（超级用户）"""
    return await UserService.remove_role(db, user_id, role_id)
