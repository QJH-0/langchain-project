"""认证 API 端点"""

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from wxai.core.security import decode_token
from wxai.db.session import get_db
from wxai.schemas.auth import (
    LoginRequest,
    RefreshTokenRequest,
    RegisterRequest,
    Token,
    UserResponse,
)
from wxai.services.auth import AuthService

router = APIRouter()
security = HTTPBearer()


@router.post("/register", response_model=UserResponse, tags=["Auth"])
async def register(user_data: RegisterRequest, db: AsyncSession = Depends(get_db)) -> UserResponse:
    """用户注册"""
    return await AuthService.register(db, user_data)


@router.post("/login", response_model=Token, tags=["Auth"])
async def login(login_data: LoginRequest, db: AsyncSession = Depends(get_db)) -> Token:
    """用户登录"""
    return await AuthService.login(db, login_data.username, login_data.password)


@router.post("/refresh", response_model=Token, tags=["Auth"])
async def refresh_token(
    refresh_data: RefreshTokenRequest, db: AsyncSession = Depends(get_db)
) -> Token:
    """刷新访问令牌"""
    return await AuthService.refresh_token(db, refresh_data.refresh_token)


@router.post("/logout", tags=["Auth"])
async def logout(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    """用户登出"""
    payload = decode_token(credentials.credentials)
    user_id = payload.get("sub")

    if user_id:
        await AuthService.logout(db, user_id)

    return {"message": "登出成功"}


@router.get("/me", response_model=UserResponse, tags=["Auth"])
async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: AsyncSession = Depends(get_db),
) -> UserResponse:
    """获取当前用户信息"""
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
    return UserResponse.model_validate(user)
