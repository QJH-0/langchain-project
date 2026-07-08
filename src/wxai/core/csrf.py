"""CSRF 保护中间件"""

import secrets
from typing import Optional
from fastapi import Request, HTTPException, Response
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
import structlog

logger = structlog.get_logger(__name__)


class CSRFMiddleware(BaseHTTPMiddleware):
    """CSRF 保护中间件"""
    
    # 不需要 CSRF 保护的方法
    SAFE_METHODS = {"GET", "HEAD", "OPTIONS", "TRACE"}
    
    # 不需要 CSRF 保护的路径
    EXEMPT_PATHS = {
        "/api/v1/auth/login",
        "/api/v1/auth/register",
        "/health",
        "/metrics",
        "/openapi.json",
        "/docs",
        "/redoc"
    }
    
    def __init__(self, app, secret_key: Optional[str] = None):
        """
        初始化 CSRF 中间件
        
        Args:
            app: FastAPI 应用
            secret_key: 用于生成 CSRF token 的密钥
        """
        super().__init__(app)
        self.secret_key = secret_key or secrets.token_urlsafe(32)
    
    def generate_token(self) -> str:
        """生成 CSRF token"""
        return secrets.token_hex(32)
    
    def verify_token(self, token: str, session_token: str) -> bool:
        """验证 CSRF token"""
        return secrets.compare_digest(token, session_token)
    
    async def dispatch(self, request: Request, call_next):
        """
        处理请求
        
        Args:
            request: FastAPI 请求
            call_next: 下一个中间件/路由
            
        Returns:
            响应
        """
        # 检查是否豁免
        if request.url.path in self.EXEMPT_PATHS:
            return await call_next(request)
        
        # 安全方法不需要 CSRF 保护
        if request.method in self.SAFE_METHODS:
            return await call_next(request)
        
        # 获取 session 中的 CSRF token
        session_token = request.cookies.get("csrf_token")
        if not session_token:
            # 如果没有 session token，生成一个新的
            session_token = self.generate_token()
        
        # 获取请求中的 CSRF token
        # 优先从 header 获取，其次从 form 获取
        request_token = request.headers.get("X-CSRF-Token")
        if not request_token:
            form_data = await request.form()
            request_token = form_data.get("csrf_token")
        
        # 验证 token
        if not request_token or not self.verify_token(request_token, session_token):
            logger.warning("CSRF token validation failed", path=request.url.path)
            return JSONResponse(
                status_code=403,
                content={
                    "code": 403,
                    "message": "CSRF token validation failed",
                    "data": None
                }
            )
        
        # 调用下一个中间件/路由
        response = await call_next(request)
        
        # 在响应中设置 CSRF token cookie
        response.set_cookie(
            key="csrf_token",
            value=session_token,
            httponly=True,
            secure=True,  # 生产环境必须启用
            samesite="strict"
        )
        
        # 在响应头中添加 CSRF token（供前端使用）
        response.headers["X-CSRF-Token"] = session_token
        
        return response


def get_csrf_token(request: Request) -> str:
    """
    获取 CSRF token
    
    Args:
        request: FastAPI 请求
        
    Returns:
        CSRF token
    """
    token = request.cookies.get("csrf_token")
    if not token:
        raise HTTPException(status_code=403, detail="CSRF token not found")
    return token


def validate_csrf_token(request: Request, token: str) -> bool:
    """
    验证 CSRF token
    
    Args:
        request: FastAPI 请求
        token: 要验证的 token
        
    Returns:
        是否有效
    """
    session_token = request.cookies.get("csrf_token")
    if not session_token:
        return False
    
    return secrets.compare_digest(token, session_token)
