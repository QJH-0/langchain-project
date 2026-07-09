"""认证 API 路由

注意：当前为最小实现，仅提供 get_current_user 依赖。
完整的认证系统（注册/登录/JWT）将在后续集成。
"""

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status

from wxai.core.dependencies import get_current_user_optional

router = APIRouter()


async def get_current_user(user: Optional[dict] = Depends(get_current_user_optional)):
    """
    获取当前已认证用户

    未登录时抛出 401 异常。
    """
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="未认证",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user
