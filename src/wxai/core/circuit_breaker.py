"""熔断器模式实现"""

import asyncio
import time
from enum import Enum, auto
from typing import Callable, Optional, Any
import structlog

logger = structlog.get_logger(__name__)


class CircuitState(Enum):
    """熔断器状态"""
    CLOSED = auto()      # 关闭状态（正常）
    OPEN = auto()        # 开启状态（熔断）
    HALF_OPEN = auto()   # 半开状态（尝试恢复）


class CircuitBreaker:
    """熔断器实现"""
    
    def __init__(
        self,
        failure_threshold: int = 5,
        recovery_timeout: float = 60.0,
        expected_exception: Exception = Exception
    ):
        """
        初始化熔断器
        
        Args:
            failure_threshold: 失败阈值，超过此值触发熔断
            recovery_timeout: 恢复超时时间（秒），熔断后等待此时间尝试恢复
            expected_exception: 预期的异常类型
        """
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self.expected_exception = expected_exception
        
        self._state = CircuitState.CLOSED
        self._failure_count = 0
        self._last_failure_time: Optional[float] = None
        self._success_count = 0
    
    @property
    def state(self) -> CircuitState:
        """获取当前状态"""
        return self._state
    
    def _should_attempt_reset(self) -> bool:
        """检查是否应该尝试重置熔断器"""
        if self._state != CircuitState.OPEN:
            return False
        
        if self._last_failure_time is None:
            return True
        
        return time.time() - self._last_failure_time >= self.recovery_timeout
    
    def _on_success(self):
        """成功时的处理"""
        if self._state == CircuitState.HALF_OPEN:
            # 半开状态下成功，恢复到关闭状态
            self._state = CircuitState.CLOSED
            self._failure_count = 0
            self._success_count = 0
            logger.info("Circuit breaker recovered to CLOSED state")
        elif self._state == CircuitState.CLOSED:
            # 关闭状态下成功，重置失败计数
            self._failure_count = 0
            self._success_count += 1
    
    def _on_failure(self):
        """失败时的处理"""
        self._failure_count += 1
        self._last_failure_time = time.time()
        
        if self._failure_count >= self.failure_threshold:
            # 达到失败阈值，触发熔断
            self._state = CircuitState.OPEN
            logger.warning(
                "Circuit breaker opened",
                failure_count=self._failure_count,
                threshold=self.failure_threshold
            )
    
    async def call(self, func: Callable, *args, **kwargs) -> Any:
        """
        调用函数，带有熔断保护
        
        Args:
            func: 要调用的函数
            *args: 位置参数
            **kwargs: 关键字参数
            
        Returns:
            函数返回值
            
        Raises:
            Exception: 函数抛出的异常或熔断器异常
        """
        # 检查熔断器状态
        if self._state == CircuitState.OPEN:
            if self._should_attempt_reset():
                # 尝试恢复
                self._state = CircuitState.HALF_OPEN
                logger.info("Circuit breaker attempting recovery (HALF_OPEN)")
            else:
                # 熔断中，直接拒绝
                raise CircuitBreakerError("Circuit breaker is OPEN")
        
        try:
            # 调用函数
            if asyncio.iscoroutinefunction(func):
                result = await func(*args, **kwargs)
            else:
                result = func(*args, **kwargs)
            
            # 成功
            self._on_success()
            return result
            
        except self.expected_exception as e:
            # 失败
            self._on_failure()
            
            if self._state == CircuitState.HALF_OPEN:
                # 半开状态下失败，重新熔断
                self._state = CircuitState.OPEN
                logger.warning("Circuit breaker reopened after failure in HALF_OPEN")
            
            raise
    
    def reset(self):
        """重置熔断器"""
        self._state = CircuitState.CLOSED
        self._failure_count = 0
        self._last_failure_time = None
        self._success_count = 0
        logger.info("Circuit breaker reset to CLOSED state")
    
    def get_stats(self) -> dict:
        """获取熔断器统计信息"""
        return {
            "state": self._state.name,
            "failure_count": self._failure_count,
            "success_count": self._success_count,
            "failure_threshold": self.failure_threshold,
            "last_failure_time": self._last_failure_time,
            "recovery_timeout": self.recovery_timeout
        }


class CircuitBreakerError(Exception):
    """熔断器异常"""
    pass


# 装饰器版本
def circuit_breaker(
    failure_threshold: int = 5,
    recovery_timeout: float = 60.0,
    expected_exception: Exception = Exception
):
    """
    熔断器装饰器
    
    Args:
        failure_threshold: 失败阈值
        recovery_timeout: 恢复超时时间（秒）
        expected_exception: 预期的异常类型
    """
    def decorator(func):
        # 为每个函数创建独立的熔断器实例
        breaker = CircuitBreaker(
            failure_threshold=failure_threshold,
            recovery_timeout=recovery_timeout,
            expected_exception=expected_exception
        )
        
        async def wrapper(*args, **kwargs):
            return await breaker.call(func, *args, **kwargs)
        
        # 添加熔断器控制方法
        wrapper._circuit_breaker = breaker
        wrapper.reset_breaker = breaker.reset
        wrapper.get_breaker_stats = breaker.get_stats
        
        return wrapper
    return decorator
