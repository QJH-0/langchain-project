"""增强日志记录，支持 trace_id 传播"""

import uuid
from contextvars import ContextVar
from typing import Optional
from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware
import structlog

# Context variable for trace_id
trace_id_var: ContextVar[Optional[str]] = ContextVar("trace_id", default=None)


def get_trace_id() -> str:
    """获取当前请求的 trace_id"""
    trace_id = trace_id_var.get()
    if trace_id is None:
        trace_id = str(uuid.uuid4())
        trace_id_var.set(trace_id)
    return trace_id


def set_trace_id(trace_id: str):
    """设置当前请求的 trace_id"""
    trace_id_var.set(trace_id)


class TraceIDMiddleware(BaseHTTPMiddleware):
    """Trace ID 中间件 - 为每个请求生成/传播 trace_id"""
    
    async def dispatch(self, request: Request, call_next):
        """
        处理请求，添加 trace_id
        
        Args:
            request: FastAPI 请求
            call_next: 下一个中间件/路由
            
        Returns:
            响应
        """
        # 从请求头获取 trace_id，如果没有则生成新的
        trace_id = request.headers.get("X-Trace-ID")
        if not trace_id:
            trace_id = str(uuid.uuid4())
        
        # 设置到 context variable
        set_trace_id(trace_id)
        
        # 调用下一个中间件/路由
        response = await call_next(request)
        
        # 在响应头中添加 trace_id
        response.headers["X-Trace-ID"] = trace_id
        
        return response


def configure_logging():
    """配置 structlog 日志"""
    
    # 配置 structlog
    structlog.configure(
        processors=[
            # 添加 trace_id
            structlog.contextvars.merge_contextvars,
            # 添加时间戳
            structlog.processors.TimeStamper(fmt="iso"),
            # 添加日志级别
            structlog.processors.add_log_level,
            # 添加调用者信息
            structlog.processors.CallsiteParameterAdder(
                [
                    structlog.processors.CallsiteParameter.FILENAME,
                    structlog.processors.CallsiteParameter.FUNC_NAME,
                    structlog.processors.CallsiteParameter.LINENO,
                ]
            ),
            # 格式化异常
            structlog.processors.StackInfoRenderer(),
            structlog.processors.format_exc_info,
            # JSON 格式输出（生产环境）
            structlog.processors.JSONRenderer() if not structlog.is_dev_mode()
            else structlog.dev.ConsoleRenderer(colors=True),
        ],
        context_class=dict,
        logger_factory=structlog.PrintLoggerFactory(),
        cache_logger_on_first_use=True,
    )


# 预配置的 logger，自动包含 trace_id
logger = structlog.get_logger(__name__)


def log_with_trace(
    message: str,
    level: str = "info",
    **kwargs
):
    """
    带有 trace_id 的日志记录
    
    Args:
        message: 日志消息
        level: 日志级别（debug, info, warning, error）
        **kwargs: 额外的日志字段
    """
    trace_id = get_trace_id()
    log_func = getattr(logger, level, logger.info)
    log_func(message, trace_id=trace_id, **kwargs)


def log_request(request: Request, **kwargs):
    """
    记录请求日志
    
    Args:
        request: FastAPI 请求
        **kwargs: 额外的日志字段
    """
    trace_id = get_trace_id()
    logger.info(
        "Request received",
        trace_id=trace_id,
        method=request.method,
        path=request.url.path,
        client=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent"),
        **kwargs
    )


def log_response(request: Request, status_code: int, duration: float, **kwargs):
    """
    记录响应日志
    
    Args:
        request: FastAPI 请求
        status_code: 响应状态码
        duration: 请求处理时长（秒）
        **kwargs: 额外的日志字段
    """
    trace_id = get_trace_id()
    logger.info(
        "Response sent",
        trace_id=trace_id,
        method=request.method,
        path=request.url.path,
        status_code=status_code,
        duration=duration,
        **kwargs
    )


def log_error(error: Exception, **kwargs):
    """
    记录错误日志
    
    Args:
        error: 异常对象
        **kwargs: 额外的日志字段
    """
    trace_id = get_trace_id()
    logger.error(
        "Error occurred",
        trace_id=trace_id,
        error_type=type(error).__name__,
        error_message=str(error),
        **kwargs,
        exc_info=error
    )
