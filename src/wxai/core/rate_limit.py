"""请求限流中间件"""

import time
from typing import Optional
from fastapi import Request, HTTPException
from fastapi.responses import JSONResponse
from redis.asyncio import Redis
import structlog

from wxai.core.config import get_redis_client

logger = structlog.get_logger(__name__)


class RateLimiter:
    """基于 Redis 的请求限流器"""
    
    def __init__(self, redis_client: Redis):
        self.redis = redis_client
    
    async def is_allowed(
        self,
        key: str,
        limit: int,
        window: int
    ) -> tuple[bool, dict]:
        """
        检查是否允许请求
        
        Args:
            key: 限流键（如用户ID、IP地址）
            limit: 时间窗口内允许的最大请求数
            window: 时间窗口（秒）
            
        Returns:
            (是否允许, 剩余信息)
        """
        try:
            current_time = time.time()
            window_start = current_time - window
            
            # 使用 Redis Sorted Set 存储请求时间戳
            pipe = self.redis.pipeline()
            
            # 移除时间窗口外的请求
            pipe.zremrangebyscore(key, 0, window_start)
            
            # 获取当前窗口内的请求数
            pipe.zcard(key)
            
            # 添加当前请求
            pipe.zadd(key, {str(current_time): current_time})
            
            # 设置过期时间
            pipe.expire(key, window + 1)
            
            results = await pipe.execute()
            current_count = results[1]
            
            remaining = max(0, limit - current_count)
            reset_time = int(current_time + window)
            
            return current_count < limit, {
                "limit": limit,
                "remaining": remaining,
                "reset": reset_time
            }
            
        except Exception as e:
            logger.error("Rate limit check failed", error=str(e))
            # Redis 出错时默认允许请求
            return True, {"limit": limit, "remaining": limit, "reset": int(time.time() + window)}


async def rate_limit_middleware(
    request: Request,
    call_next,
    default_limit: int = 100,
    default_window: int = 60
):
    """
    请求限流中间件
    
    Args:
        request: FastAPI 请求
        call_next: 下一个中间件/路由
        default_limit: 默认限流请求数
        default_window: 默认时间窗口（秒）
    """
    try:
        # 获取 Redis 客户端
        redis_client = await get_redis_client()
        if not redis_client:
            # Redis 不可用时跳过限流
            return await call_next(request)
        
        limiter = RateLimiter(redis_client)
        
        # 生成限流键（基于客户端 IP）
        client_ip = request.client.host if request.client else "unknown"
        limit_key = f"rate_limit:{client_ip}"
        
        # 检查是否允许请求
        allowed, info = await limiter.is_allowed(
            key=limit_key,
            limit=default_limit,
            window=default_window
        )
        
        # 添加响应头
        response = await call_next(request)
        response.headers["X-RateLimit-Limit"] = str(info["limit"])
        response.headers["X-RateLimit-Remaining"] = str(info["remaining"])
        response.headers["X-RateLimit-Reset"] = str(info["reset"])
        
        if not allowed:
            return JSONResponse(
                status_code=429,
                content={
                    "code": 429,
                    "message": "Too many requests",
                    "data": {
                        "limit": info["limit"],
                        "window": default_window
                    }
                }
            )
        
        return response
        
    except Exception as e:
        logger.error("Rate limit middleware failed", error=str(e))
        # 限流出错时允许请求继续
        return await call_next(request)


# 装饰器版本
def rate_limit(limit: int = 100, window: int = 60, key_func=None):
    """
    请求限流装饰器
    
    Args:
        limit: 时间窗口内允许的最大请求数
        window: 时间窗口（秒）
        key_func: 自定义键生成函数，接收 request 参数
    """
    def decorator(func):
        async def wrapper(*args, **kwargs):
            try:
                # 获取 Redis 客户端
                redis_client = await get_redis_client()
                if not redis_client:
                    return await func(*args, **kwargs)
                
                limiter = RateLimiter(redis_client)
                
                # 获取请求对象（从参数中查找）
                request = None
                for arg in args:
                    if isinstance(arg, Request):
                        request = arg
                        break
                
                if not request:
                    return await func(*args, **kwargs)
                
                # 生成限流键
                if key_func:
                    limit_key = key_func(request)
                else:
                    client_ip = request.client.host if request.client else "unknown"
                    limit_key = f"rate_limit:{client_ip}"
                
                # 检查是否允许请求
                allowed, info = await limiter.is_allowed(
                    key=limit_key,
                    limit=limit,
                    window=window
                )
                
                if not allowed:
                    raise HTTPException(
                        status_code=429,
                        detail=f"Rate limit exceeded: {limit} requests per {window}s"
                    )
                
                return await func(*args, **kwargs)
                
            except HTTPException:
                raise
            except Exception as e:
                logger.error("Rate limit decorator failed", error=str(e))
                return await func(*args, **kwargs)
        
        return wrapper
    return decorator
