"""请求 ID 中间件"""

import uuid
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.types import ASGIApp


class RequestIDMiddleware(BaseHTTPMiddleware):
    """请求 ID 中间件 - 为每个请求生成唯一 ID"""

    def __init__(self, app: ASGIApp, header_name: str = "X-Request-ID"):
        super().__init__(app)
        self.header_name = header_name

    async def dispatch(self, request, call_next):
        # 检查是否已有请求 ID
        request_id = request.headers.get(self.header_name)
        if not request_id:
            request_id = str(uuid.uuid4())

        # 将请求 ID 添加到请求状态
        request.state.request_id = request_id

        # 调用下一个中间件/路由
        response = await call_next(request)

        # 将请求 ID 添加到响应头
        response.headers[self.header_name] = request_id

        return response
