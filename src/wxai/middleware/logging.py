"""结构化日志中间件"""

import logging
import time
from typing import Callable

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.types import ASGIApp

import structlog

from wxai.core.config import settings


def configure_logging() -> None:
    """配置结构化日志"""
    if settings.log_format == "json":
        structlog.configure(
            processors=[
                structlog.contextvars.merge_contextvars,
                structlog.processors.add_log_level,
                structlog.processors.TimeStamper(fmt="iso"),
                structlog.processors.JSONRenderer(),
            ],
            wrapper_class=structlog.make_filtering_bound_logger(settings.log_level),
            context_class=dict,
            logger_factory=structlog.PrintLoggerFactory(),
            cache_logger_on_first_use=True,
        )
    else:
        structlog.configure(
            processors=[
                structlog.contextvars.merge_contextvars,
                structlog.processors.add_log_level,
                structlog.processors.TimeStamper(fmt="iso"),
                structlog.dev.ConsoleRenderer(),
            ],
            wrapper_class=structlog.make_filtering_bound_logger(settings.log_level),
            context_class=dict,
            logger_factory=structlog.PrintLoggerFactory(),
            cache_logger_on_first_use=True,
        )


class LoggingMiddleware(BaseHTTPMiddleware):
    """日志中间件 - 记录请求/响应信息"""

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        # 记录请求开始时间
        start_time = time.time()

        # 获取请求 ID
        request_id = getattr(request.state, "request_id", "unknown")

        # 记录请求信息
        logger = structlog.get_logger()
        logger.info(
            "request_started",
            method=request.method,
            path=request.url.path,
            query_params=str(request.query_params),
            client=request.client.host if request.client else "unknown",
            request_id=request_id,
        )

        # 调用下一个中间件/路由
        try:
            response = await call_next(request)
        except Exception as e:
            # 记录异常
            logger.error(
                "request_failed",
                method=request.method,
                path=request.url.path,
                error=str(e),
                request_id=request_id,
                duration=time.time() - start_time,
            )
            raise

        # 记录响应信息
        duration = time.time() - start_time
        logger.info(
            "request_completed",
            method=request.method,
            path=request.url.path,
            status_code=response.status_code,
            request_id=request_id,
            duration=duration,
        )

        return response
