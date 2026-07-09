"""通用依赖"""

from typing import Optional

from fastapi import Depends, Request


async def get_current_user_optional(request: Request) -> Optional[dict]:
    """
    获取当前用户（可选）

    未登录时返回 None，不抛出异常。
    后续集成完整认证系统后替换实现。
    """
    # 从请求状态中获取用户信息（由认证中间件设置）
    user = getattr(request.state, "user", None)
    if user:
        return user

    # 尝试从 Authorization header 解析（后续实现 JWT 解析）
    # auth_header = request.headers.get("Authorization")
    # if auth_header and auth_header.startswith("Bearer "):
    #     token = auth_header.split(" ", 1)[1]
    #     return await _decode_user_from_token(token)

    return None
