"""数据库查询缓存工具"""

import json
import hashlib
from typing import Optional, Callable, Any, Union
from functools import wraps
import asyncio
from redis.asyncio import Redis
import structlog

from wxai.core.config import get_redis_client

logger = structlog.get_logger(__name__)


def generate_cache_key(prefix: str, *args, **kwargs) -> str:
    """
    生成缓存键
    
    Args:
        prefix: 键前缀
        *args: 位置参数
        **kwargs: 关键字参数
        
    Returns:
        缓存键
    """
    # 序列化参数
    key_data = {
        "args": args,
        "kwargs": sorted(kwargs.items()) if kwargs else []
    }
    
    # 生成哈希
    key_hash = hashlib.md5(json.dumps(key_data, sort_keys=True, default=str).encode()).hexdigest()
    
    return f"{prefix}:{key_hash}"


class QueryCache:
    """数据库查询缓存"""
    
    def __init__(self, redis_client: Redis, default_ttl: int = 300):
        """
        初始化缓存
        
        Args:
            redis_client: Redis 客户端
            default_ttl: 默认过期时间（秒）
        """
        self.redis = redis_client
        self.default_ttl = default_ttl
    
    async def get(self, key: str) -> Optional[Any]:
        """获取缓存"""
        try:
            value = await self.redis.get(key)
            if value:
                return json.loads(value)
            return None
        except Exception as e:
            logger.error("Cache get failed", key=key, error=str(e))
            return None
    
    async def set(self, key: str, value: Any, ttl: Optional[int] = None) -> bool:
        """设置缓存"""
        try:
            ttl = ttl or self.default_ttl
            serialized = json.dumps(value, default=str)
            await self.redis.setex(key, ttl, serialized)
            return True
        except Exception as e:
            logger.error("Cache set failed", key=key, error=str(e))
            return False
    
    async def delete(self, key: str) -> bool:
        """删除缓存"""
        try:
            await self.redis.delete(key)
            return True
        except Exception as e:
            logger.error("Cache delete failed", key=key, error=str(e))
            return False
    
    async def delete_pattern(self, pattern: str) -> int:
        """批量删除缓存（按模式）"""
        try:
            keys = await self.redis.keys(pattern)
            if keys:
                await self.redis.delete(*keys)
            return len(keys)
        except Exception as e:
            logger.error("Cache delete pattern failed", pattern=pattern, error=str(e))
            return 0
    
    async def clear(self) -> bool:
        """清空所有缓存"""
        try:
            await self.redis.flushdb()
            return True
        except Exception as e:
            logger.error("Cache clear failed", error=str(e))
            return False


def cached(
    prefix: str,
    ttl: int = 300,
    key_func: Optional[Callable] = None,
    skip_cache: bool = False
):
    """
    缓存装饰器
    
    Args:
        prefix: 缓存键前缀
        ttl: 过期时间（秒）
        key_func: 自定义键生成函数
        skip_cache: 是否跳过缓存
    """
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        async def wrapper(*args, **kwargs):
            # 如果跳过缓存，直接调用函数
            if skip_cache:
                return await func(*args, **kwargs)
            
            try:
                # 获取 Redis 客户端
                redis_client = await get_redis_client()
                if not redis_client:
                    return await func(*args, **kwargs)
                
                cache = QueryCache(redis_client, ttl)
                
                # 生成缓存键
                if key_func:
                    cache_key = key_func(*args, **kwargs)
                else:
                    cache_key = generate_cache_key(prefix, *args, **kwargs)
                
                # 尝试从缓存获取
                cached_value = await cache.get(cache_key)
                if cached_value is not None:
                    logger.debug("Cache hit", key=cache_key)
                    return cached_value
                
                # 缓存未命中，调用函数
                logger.debug("Cache miss", key=cache_key)
                result = await func(*args, **kwargs)
                
                # 存入缓存
                await cache.set(cache_key, result, ttl)
                
                return result
                
            except Exception as e:
                logger.error("Cache decorator failed", error=str(e))
                # 缓存出错时直接调用函数
                return await func(*args, **kwargs)
        
        # 添加缓存控制方法
        wrapper._cache_prefix = prefix
        wrapper._cache_ttl = ttl
        
        return wrapper
    return decorator


def invalidate_cache(prefix: str, *args, **kwargs):
    """
    使缓存失效
    
    Args:
        prefix: 缓存键前缀
        *args: 用于生成键的参数
        **kwargs: 用于生成键的参数
    """
    async def _invalidate():
        try:
            redis_client = await get_redis_client()
            if not redis_client:
                return
            
            cache_key = generate_cache_key(prefix, *args, **kwargs)
            await redis_client.delete(cache_key)
            logger.info("Cache invalidated", key=cache_key)
        except Exception as e:
            logger.error("Cache invalidation failed", error=str(e))
    
    return _invalidate


def invalidate_cache_pattern(pattern: str):
    """
    按模式使缓存失效
    
    Args:
        pattern: 缓存键模式（如 "user:*"）
    """
    async def _invalidate():
        try:
            redis_client = await get_redis_client()
            if not redis_client:
                return
            
            keys = await redis_client.keys(pattern)
            if keys:
                await redis_client.delete(*keys)
                logger.info("Cache pattern invalidated", pattern=pattern, count=len(keys))
        except Exception as e:
            logger.error("Cache pattern invalidation failed", error=str(e))
    
    return _invalidate
