"""认证服务"""

from datetime import datetime, timedelta
from typing import Any

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from wxai.core.config import settings
from wxai.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    get_password_hash,
    validate_password_strength,
    verify_password,
)
from wxai.models.role import Role
from wxai.models.user import User
from wxai.schemas.auth import Token, UserCreate, UserResponse


class AuthService:
    """认证服务"""

    @staticmethod
    async def register(db: AsyncSession, user_data: UserCreate) -> UserResponse:
        """用户注册"""
        # 检查用户名是否已存在
        result = await db.execute(select(User).where(User.username == user_data.username))
        if result.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="用户名已存在",
            )

        # 检查邮箱是否已存在
        result = await db.execute(select(User).where(User.email == user_data.email))
        if result.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="邮箱已被注册",
            )

        # 验证密码强度
        is_valid, message = validate_password_strength(user_data.password)
        if not is_valid:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=message,
            )

        # 创建用户
        user = User(
            username=user_data.username,
            email=user_data.email,
            full_name=user_data.full_name,
            is_active=True,
            is_verified=False,
        )
        user.set_password(user_data.password)

        db.add(user)
        await db.commit()
        await db.refresh(user)

        # 分配默认角色（普通用户）
        default_role = await db.execute(select(Role).where(Role.code == "user"))
        role = default_role.scalar_one_or_none()
        if role:
            user.roles.append(role)
            await db.commit()

        return UserResponse.model_validate(user)

    @staticmethod
    async def login(db: AsyncSession, username: str, password: str) -> Token:
        """用户登录"""
        # 查找用户（支持用户名或邮箱登录）
        result = await db.execute(
            select(User).where((User.username == username) | (User.email == username))
        )
        user = result.scalar_one_or_none()

        if not user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="用户名或密码错误",
            )

        # 检查账户是否被锁定
        if user.is_locked():
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="账户已被锁定，请稍后再试",
            )

        # 验证密码
        if not user.verify_password(password):
            # 增加失败登录次数
            user.increment_failed_login()

            # 如果失败次数达到5次，锁定账户15分钟
            if user.failed_login_attempts >= 5:
                user.locked_until = datetime.utcnow() + timedelta(minutes=15)

            await db.commit()
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="用户名或密码错误",
            )

        # 检查账户是否激活
        if not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="账户已被禁用",
            )

        # 重置失败登录次数
        user.reset_failed_login()
        user.last_login_at = datetime.utcnow()
        await db.commit()

        # 生成令牌
        access_token = create_access_token(subject=user.id)
        refresh_token = create_refresh_token(subject=user.id)
        expires_in = settings.access_token_expire_minutes * 60

        return Token(
            access_token=access_token,
            refresh_token=refresh_token,
            token_type="bearer",
            expires_in=expires_in,
        )

    @staticmethod
    async def refresh_token(db: AsyncSession, refresh_token: str) -> Token:
        """刷新令牌"""
        payload = decode_token(refresh_token)

        if not payload or payload.get("type") != "refresh":
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="无效的刷新令牌",
            )

        user_id = payload.get("sub")
        if not user_id:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="无效的刷新令牌",
            )

        # 查找用户
        result = await db.execute(select(User).where(User.id == user_id))
        user = result.scalar_one_or_none()

        if not user or not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="用户不存在或已被禁用",
            )

        # 生成新令牌
        access_token = create_access_token(subject=user.id)
        new_refresh_token = create_refresh_token(subject=user.id)
        expires_in = settings.access_token_expire_minutes * 60

        return Token(
            access_token=access_token,
            refresh_token=new_refresh_token,
            token_type="bearer",
            expires_in=expires_in,
        )

    @staticmethod
    async def get_current_user(db: AsyncSession, user_id: str) -> User:
        """获取当前用户"""
        result = await db.execute(select(User).where(User.id == user_id))
        user = result.scalar_one_or_none()

        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="用户不存在",
            )

        if not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="账户已被禁用",
            )

        return user

    @staticmethod
    async def logout(db: AsyncSession, user_id: str) -> None:
        """用户登出（将刷新令牌加入黑名单）"""
        # TODO: 实现令牌黑名单（使用 Redis）
        pass
