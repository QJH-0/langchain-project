"""模型路由服务单元测试"""

import pytest
from unittest.mock import AsyncMock, MagicMock
from sqlalchemy.ext.asyncio import AsyncSession
from wxai.services.model_router import ModelRouterService, CircuitBreaker
from wxai.schemas.ai_model import AIModelConfigCreate


@pytest.mark.asyncio
async def test_circuit_breaker_basic():
    """测试熔断器基本功能"""
    cb = CircuitBreaker(failure_threshold=3, timeout_seconds=60)
    
    # 初始状态
    assert cb.can_attempt() is True
    assert cb.is_open is False
    
    # 记录失败
    cb.record_failure()
    assert cb.failure_count == 1
    assert cb.is_open is False
    
    # 达到阈值
    cb.record_failure()
    cb.record_failure()
    assert cb.is_open is True
    assert cb.can_attempt() is False


@pytest.mark.asyncio
async def test_circuit_breaker_timeout():
    """测试熔断器超时恢复"""
    from datetime import datetime, timedelta
    
    cb = CircuitBreaker(failure_threshold=2, timeout_seconds=1)
    
    # 打开熔断器
    cb.record_failure()
    cb.record_failure()
    assert cb.is_open is True
    
    # 模拟超时
    cb.last_failure_time = datetime.now() - timedelta(seconds=2)
    
    # 应该可以尝试
    assert cb.can_attempt() is True


@pytest.mark.asyncio
async def test_circuit_breaker_success_reset():
    """测试成功后重置熔断器"""
    cb = CircuitBreaker(failure_threshold=3)
    
    # 记录失败
    cb.record_failure()
    cb.record_failure()
    assert cb.failure_count == 2
    
    # 记录成功
    cb.record_success()
    assert cb.failure_count == 0
    assert cb.is_open is False


@pytest.mark.asyncio
async def test_create_model_config(db: AsyncSession):
    """测试创建模型配置"""
    service = ModelRouterService(db)
    
    config_data = AIModelConfigCreate(
        name="test_model",
        provider="openai",
        model_id="gpt-4",
        api_key="test_key",
        temperature=0.7,
        is_primary=True,
    )
    
    config = await service.create_model_config(config_data)
    assert config.id is not None
    assert config.name == "test_model"
    assert config.provider == "openai"
    assert config.is_primary is True


@pytest.mark.asyncio
async def test_list_models(db: AsyncSession):
    """测试列出模型配置"""
    service = ModelRouterService(db)
    
    # 创建多个配置
    for i in range(3):
        config_data = AIModelConfigCreate(
            name=f"model_{i}",
            provider="openai",
            model_id=f"gpt-{i}",
        )
        await service.create_model_config(config_data)
    
    # 列出配置
    configs = await service.list_models()
    assert len(configs) >= 3


@pytest.mark.asyncio
async def test_update_model_config(db: AsyncSession):
    """测试更新模型配置"""
    service = ModelRouterService(db)
    
    config_data = AIModelConfigCreate(
        name="update_test",
        provider="openai",
        model_id="gpt-4",
    )
    config = await service.create_model_config(config_data)
    
    # 更新配置
    from wxai.schemas.ai_model import AIModelConfigUpdate
    update_data = AIModelConfigUpdate(
        temperature=0.5,
        is_enabled=False,
    )
    updated = await service.update_model_config(config.id, update_data)
    
    assert updated.temperature == 0.5
    assert updated.is_enabled is False


@pytest.mark.asyncio
async def test_delete_model_config(db: AsyncSession):
    """测试删除模型配置"""
    service = ModelRouterService(db)
    
    config_data = AIModelConfigCreate(
        name="delete_test",
        provider="openai",
        model_id="gpt-4",
    )
    config = await service.create_model_config(config_data)
    
    # 删除配置
    success = await service.delete_model_config(config.id)
    assert success is True
    
    # 验证已删除
    deleted = await service.get_model_config(config.id)
    assert deleted is None


@pytest.mark.asyncio
async def test_duplicate_model_name(db: AsyncSession):
    """测试重复模型名称"""
    service = ModelRouterService(db)
    
    config_data = AIModelConfigCreate(
        name="duplicate",
        provider="openai",
        model_id="gpt-4",
    )
    await service.create_model_config(config_data)
    
    # 尝试创建同名配置
    with pytest.raises(ValueError, match="已存在"):
        await service.create_model_config(config_data)
