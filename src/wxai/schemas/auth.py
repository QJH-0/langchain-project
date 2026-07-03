"""认证相关 Schema"""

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


class UserInDB(UserBase):
    """数据库中的用户"""
    id: str
    is_active: bool
    is_superuser: bool
    is_verified: bool
    avatar_url: str | None
    bio: str | None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class Token(BaseModel):
    """令牌响应"""
    access_token: str = Field(..., description="访问令牌")
    refresh_token: str = Field(..., description="刷新令牌")
    token_type: str = Field(default="bearer", description="令牌类型")
    expires_in: int = Field(..., description="过期时间（秒）")


class TokenPayload(BaseModel):
    """令牌载荷"""
    sub: str | None = Field(None, description="主题")
    exp: datetime | None = Field(None, description="过期时间")
    type: str = Field(..., description="令牌类型")


class LoginRequest(BaseModel):
    """登录请求"""
    username: str = Field(..., description="用户名或邮箱")
    password: str = Field(..., description="密码")


class RegisterRequest(UserCreate):
    """注册请求"""
    pass


class RefreshTokenRequest(BaseModel):
    """刷新令牌请求"""
    refresh_token: str = Field(..., description="刷新令牌")


class UserResponse(BaseModel):
    """用户响应"""
    id: str
    username: str
    email: str
    full_name: str | None
    avatar_url: str | None
    bio: str | None
    is_active: bool
    is_verified: bool
    created_at: datetime

    class Config:
        from_attributes = True
