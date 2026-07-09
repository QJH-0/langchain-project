"""通用依赖"""

import logging
from typing import Optional

from fastapi import Depends, Request
from jose import JWTError, jwt

from wxai.core.config import settings

logger = logging.getLogger(__name__)


async def get_current_user_optional(request: Request) -> Optional[dict]:
    """
    获取当前用户（可选）

    未登录时返回 None，不抛出异常。
    从 Authorization header 解析 JWT Token。
    """
    # 从请求状态中获取用户信息（由认证中间件设置）
    user = getattr(request.state, "user", None)
    if user:
        return user

    # 从 Authorization header 解析 JWT
    auth_header = request.headers.get("Authorization")
    if auth_header and auth_header.startswith("Bearer "):
        token = auth_header.split(" ", 1)[1]
        try:
            payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
            # 只接受 access token
            if payload.get("type") == "access" or "type" not in payload:
                return payload
        except JWTError:
            logger.debug("JWT decode failed, treating as anonymous user")
            return None

    return None
