"""用户管理相关 Schema"""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, EmailStr, Field


class UserBase(BaseModel):
    """用户基础信息"""
    username: str = Field(..., min_length=3, max_length=50, description="用户名")
    email: EmailStr = Field(..., description="邮箱")
    full_name: str | None = Field(None, max_length=100, description="全名")


class UserCreate(UserBase):
    """用户创建"""
    password: str = Field(..., min_length=8, max_length=100, description="密码")


class UserUpdate(BaseModel):
    """用户更新"""
    full_name: str | None = Field(None, max_length=100, description="全名")
    avatar_url: str | None = Field(None, max_length=500, description="头像URL")
    bio: str | None = Field(None, description="个人简介")
    is_active: bool | None = Field(None, description="是否激活")


class UserResponse(BaseModel):
    """用户响应"""
    id: str
    username: str
    email: str
    full_name: str | None
    avatar_url: str | None
    bio: str | None
    is_active: bool
    is_superuser: bool
    is_verified: bool
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class RoleResponse(BaseModel):
    """角色响应"""
    id: str
    name: str
    code: str
    description: str | None
    is_active: bool

    class Config:
        from_attributes = True


class UserWithRolesResponse(UserResponse):
    """带角色的用户响应"""
    roles: list[RoleResponse] = Field(default_factory=list)


class PermissionResponse(BaseModel):
    """权限响应"""
    id: str
    name: str
    code: str
    resource: str
    action: str
    description: str | None

    class Config:
        from_attributes = True
