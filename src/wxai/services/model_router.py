"""多模型路由服务"""

import asyncio
import time
from datetime import datetime, timedelta
from typing import Optional, Dict, Any, List
from functools import lru_cache
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, or_, update
from langchain_openai import ChatOpenAI
from langchain_anthropic import ChatAnthropic
from langchain_core.language_models.base import BaseLanguageModel
from langchain_core.messages import BaseMessage, HumanMessage, SystemMessage

from wxai.models.ai_model import AIModelConfig
from wxai.schemas.ai_model import (
    AIModelConfigCreate,
    AIModelConfigUpdate,
    AIModelConfigResponse,
    AIModelHealthCheck,
)
from wxai.core.config import settings


class CircuitBreaker:
    """熔断器"""

    def __init__(self, failure_threshold: int = 5, timeout_seconds: int = 60):
        self.failure_threshold = failure_threshold
        self.timeout_seconds = timeout_seconds
        self.failure_count = 0
        self.last_failure_time: Optional[datetime] = None
        self.is_open = False

    def record_failure(self):
        """记录失败"""
        self.failure_count += 1
        self.last_failure_time = datetime.now()
        
        if self.failure_count >= self.failure_threshold:
            self.is_open = True

    def record_success(self):
        """记录成功"""
        self.failure_count = 0
        self.last_failure_time = None
        self.is_open = False

    def can_attempt(self) -> bool:
        """检查是否可以尝试请求"""
        if not self.is_open:
            return True
        
        if self.last_failure_time:
            elapsed = datetime.now() - self.last_failure_time
            if elapsed.total_seconds() >= self.timeout_seconds:
                # 超时后尝试半开状态
                self.is_open = False
                self.failure_count = 0
                return True
        
        return False


class ModelRouterService:
    """多模型路由服务"""

    def __init__(self, db: AsyncSession):
        self.db = db
        self._circuit_breakers: Dict[int, CircuitBreaker] = {}
        self._rate_limiters: Dict[int, List[datetime]] = {}
        # 使用 lru_cache 缓存模型实例，最多缓存 32 个
        self._model_cache = lru_cache(maxsize=32)(self._create_langchain_model)

    async def create_model_config(
        self, config_data: AIModelConfigCreate
    ) -> AIModelConfigResponse:
        """创建模型配置"""
        # 检查名称是否已存在
        existing = await self.db.execute(
            select(AIModelConfig).where(AIModelConfig.name == config_data.name)
        )
        if existing.scalar_one_or_none():
            raise ValueError(f"模型配置名称 '{config_data.name}' 已存在")

        # 如果设置为主模型，取消其他主模型
        if config_data.is_primary:
            await self.db.execute(
                update(AIModelConfig)
                .where(AIModelConfig.is_primary == True)
                .values(is_primary=False)
            )

        db_config = AIModelConfig(**config_data.model_dump())
        self.db.add(db_config)
        await self.db.commit()
        await self.db.refresh(db_config)

        return AIModelConfigResponse.model_validate(db_config)

    async def get_model_config(self, config_id: int) -> Optional[AIModelConfigResponse]:
        """获取模型配置"""
        result = await self.db.execute(
            select(AIModelConfig).where(AIModelConfig.id == config_id)
        )
        db_config = result.scalar_one_or_none()
        if not db_config:
            return None
        return AIModelConfigResponse.model_validate(db_config)

    async def list_models(
        self,
        provider: Optional[str] = None,
        is_enabled: Optional[bool] = None,
        is_healthy: Optional[bool] = None,
    ) -> List[AIModelConfigResponse]:
        """列出模型配置"""
        query = select(AIModelConfig)
        
        if provider:
            query = query.where(AIModelConfig.provider == provider)
        if is_enabled is not None:
            query = query.where(AIModelConfig.is_enabled == is_enabled)
        if is_healthy is not None:
            query = query.where(AIModelConfig.is_healthy == is_healthy)
        
        query = query.order_by(AIModelConfig.priority.desc(), AIModelConfig.id.asc())
        
        result = await self.db.execute(query)
        configs = result.scalars().all()
        return [AIModelConfigResponse.model_validate(c) for c in configs]

    async def update_model_config(
        self, config_id: int, config_data: AIModelConfigUpdate
    ) -> Optional[AIModelConfigResponse]:
        """更新模型配置"""
        result = await self.db.execute(
            select(AIModelConfig).where(AIModelConfig.id == config_id)
        )
        db_config = result.scalar_one_or_none()
        if not db_config:
            return None

        update_data = config_data.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(db_config, field, value)

        # 清除缓存（lru_cache 不支持直接删除，需要重新初始化）
        self._model_cache.cache_clear()

        await self.db.commit()
        await self.db.refresh(db_config)

        return AIModelConfigResponse.model_validate(db_config)

    async def delete_model_config(self, config_id: int) -> bool:
        """删除模型配置"""
        result = await self.db.execute(
            select(AIModelConfig).where(AIModelConfig.id == config_id)
        )
        db_config = result.scalar_one_or_none()
        if not db_config:
            return False

        # 清除缓存
        self._model_cache.cache_clear()
        if config_id in self._circuit_breakers:
            del self._circuit_breakers[config_id]

        await self.db.delete(db_config)
        await self.db.commit()
        return True

    async def get_primary_model(self) -> Optional[BaseLanguageModel]:
        """获取主模型"""
        result = await self.db.execute(
            select(AIModelConfig)
            .where(and_(AIModelConfig.is_primary == True, AIModelConfig.is_enabled == True))
            .order_by(AIModelConfig.priority.desc())
            .limit(1)
        )
        config = result.scalar_one_or_none()
        if not config:
            # 如果没有主模型，获取优先级最高的健康模型
            return await self.get_best_model()
        
        return await self._get_langchain_model(config)

    async def get_best_model(self) -> Optional[BaseLanguageModel]:
        """获取最佳模型（根据优先级和健康状态）"""
        result = await self.db.execute(
            select(AIModelConfig)
            .where(
                and_(
                    AIModelConfig.is_enabled == True,
                    AIModelConfig.is_healthy == True,
                    AIModelConfig.circuit_breaker_open == False
                )
            )
            .order_by(AIModelConfig.priority.desc())
            .limit(1)
        )
        config = result.scalar_one_or_none()
        if not config:
            return None
        
        return await self._get_langchain_model(config)

    async def get_model_by_id(self, config_id: int) -> Optional[BaseLanguageModel]:
        """根据 ID 获取模型"""
        result = await self.db.execute(
            select(AIModelConfig).where(AIModelConfig.id == config_id)
        )
        config = result.scalar_one_or_none()
        if not config or not config.is_enabled:
            return None
        
        return await self._get_langchain_model(config)

    def _create_langchain_model(self, config: AIModelConfig) -> BaseLanguageModel:
        """创建 LangChain 模型实例（用于 lru_cache）"""
        # 根据提供商创建模型
        if config.provider.lower() == "openai":
            model = ChatOpenAI(
                model=config.model_id,
                base_url=config.base_url or "https://api.openai.com/v1",
                api_key=config.api_key or settings.openai_api_key,
                temperature=config.temperature,
                max_tokens=config.max_tokens,
                streaming=True,
            )
        elif config.provider.lower() == "anthropic":
            model = ChatAnthropic(
                model=config.model_id,
                api_key=config.api_key or settings.anthropic_api_key,
                temperature=config.temperature,
                max_tokens=config.max_tokens,
                streaming=True,
            )
        else:
            raise ValueError(f"不支持的提供商: {config.provider}")

        return model

    async def _get_langchain_model(self, config: AIModelConfig) -> BaseLanguageModel:
        """获取 LangChain 模型实例（带缓存）"""
        return self._model_cache(config)

    async def check_rate_limit(self, config_id: int) -> bool:
        """检查速率限制"""
        result = await self.db.execute(
            select(AIModelConfig).where(AIModelConfig.id == config_id)
        )
        config = result.scalar_one_or_none()
        if not config or not config.rpm_limit:
            return True

        now = datetime.now()
        minute_ago = now - timedelta(minutes=1)
        
        if config_id not in self._rate_limiters:
            self._rate_limiters[config_id] = []
        
        # 清理过期的请求记录
        self._rate_limiters[config_id] = [
            t for t in self._rate_limiters[config_id] if t > minute_ago
        ]
        
        # 检查是否超过限制
        if len(self._rate_limiters[config_id]) >= config.rpm_limit:
            return False
        
        # 记录当前请求
        self._rate_limiters[config_id].append(now)
        return True

    async def health_check(self, config_id: int) -> AIModelHealthCheck:
        """健康检查"""
        result = await self.db.execute(
            select(AIModelConfig).where(AIModelConfig.id == config_id)
        )
        config = result.scalar_one_or_none()
        if not config:
            return AIModelHealthCheck(
                model_id=config_id,
                is_healthy=False,
                error="模型配置不存在"
            )

        # 检查熔断器
        if config_id not in self._circuit_breakers:
            self._circuit_breakers[config_id] = CircuitBreaker()
        
        circuit_breaker = self._circuit_breakers[config_id]
        if not circuit_breaker.can_attempt():
            return AIModelHealthCheck(
                model_id=config_id,
                is_healthy=False,
                error="熔断器已打开"
            )

        try:
            model = await self._get_langchain_model(config)
            start_time = time.time()
            
            # 发送测试请求
            test_message = HumanMessage(content="Hi")
            await model.ainvoke([test_message])
            
            latency_ms = (time.time() - start_time) * 1000
            
            # 更新健康状态
            config.is_healthy = True
            config.last_health_check = datetime.now()
            config.failure_count = 0
            config.circuit_breaker_open = False
            circuit_breaker.record_success()
            
            # 更新平均延迟
            if config.avg_latency_ms is None:
                config.avg_latency_ms = latency_ms
            else:
                config.avg_latency_ms = (config.avg_latency_ms * 0.9) + (latency_ms * 0.1)
            
            await self.db.commit()
            
            return AIModelHealthCheck(
                model_id=config_id,
                is_healthy=True,
                latency_ms=latency_ms
            )
        except Exception as e:
            # 记录失败
            config.is_healthy = False
            config.failure_count += 1
            config.last_health_check = datetime.now()
            config.total_failures += 1
            circuit_breaker.record_failure()
            
            # 检查是否需要打开熔断器
            if circuit_breaker.is_open:
                config.circuit_breaker_open = True
                config.circuit_breaker_opened_at = datetime.now()
            
            await self.db.commit()
            
            return AIModelHealthCheck(
                model_id=config_id,
                is_healthy=False,
                error=str(e)
            )

    async def record_usage(
        self,
        config_id: int,
        input_tokens: int,
        output_tokens: int,
        latency_ms: float,
        success: bool,
    ):
        """记录使用情况"""
        result = await self.db.execute(
            select(AIModelConfig).where(AIModelConfig.id == config_id)
        )
        config = result.scalar_one_or_none()
        if not config:
            return

        config.total_requests += 1
        config.total_tokens += input_tokens + output_tokens
        
        if not success:
            config.total_failures += 1
            if config_id not in self._circuit_breakers:
                self._circuit_breakers[config_id] = CircuitBreaker()
            self._circuit_breakers[config_id].record_failure()
        else:
            if config_id not in self._circuit_breakers:
                self._circuit_breakers[config_id] = CircuitBreaker()
            self._circuit_breakers[config_id].record_success()

        # 更新平均延迟
        if config.avg_latency_ms is None:
            config.avg_latency_ms = latency_ms
        else:
            config.avg_latency_ms = (config.avg_latency_ms * 0.95) + (latency_ms * 0.05)

        await self.db.commit()

    async def get_fallback_model(self, exclude_ids: List[int] = None) -> Optional[BaseLanguageModel]:
        """获取备用模型"""
        exclude_ids = exclude_ids or []
        
        result = await self.db.execute(
            select(AIModelConfig)
            .where(
                and_(
                    AIModelConfig.is_enabled == True,
                    AIModelConfig.is_backup == True,
                    AIModelConfig.is_healthy == True,
                    AIModelConfig.circuit_breaker_open == False,
                    ~AIModelConfig.id.in_(exclude_ids) if exclude_ids else True
                )
            )
            .order_by(AIModelConfig.priority.desc())
            .limit(1)
        )
        config = result.scalar_one_or_none()
        if not config:
            # 如果没有备用模型，尝试获取其他健康模型
            result = await self.db.execute(
                select(AIModelConfig)
                .where(
                    and_(
                        AIModelConfig.is_enabled == True,
                        AIModelConfig.is_healthy == True,
                        AIModelConfig.circuit_breaker_open == False,
                        ~AIModelConfig.id.in_(exclude_ids) if exclude_ids else True
                    )
                )
                .order_by(AIModelConfig.priority.desc())
                .limit(1)
            )
            config = result.scalar_one_or_none()
        
        if not config:
            return None
        
        return await self._get_langchain_model(config)
