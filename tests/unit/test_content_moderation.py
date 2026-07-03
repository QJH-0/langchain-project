"""内容审核服务单元测试"""

import pytest
from sqlalchemy.ext.asyncio import AsyncSession
from wxai.services.content_moderation import ContentModerationService
from wxai.schemas.ai_task import ContentModerationRequest


@pytest.mark.asyncio
async def test_sensitive_keyword_check(db: AsyncSession):
    """测试敏感词检测"""
    service = ContentModerationService(db)
    
    # 添加测试敏感词
    service.add_sensitive_words("test", ["badword", "spam"])
    
    # 测试包含敏感词的内容
    request = ContentModerationRequest(
        content="This contains badword",
        content_type="text"
    )
    result = await service.moderate_content(request)
    
    assert result.is_safe is False or result.result == "warning"
    assert "test" in result.categories


@pytest.mark.asyncio
async def test_clean_content(db: AsyncSession):
    """测试清洁内容"""
    service = ContentModerationService(db)
    
    request = ContentModerationRequest(
        content="This is a clean and safe message",
        content_type="text"
    )
    result = await service.moderate_content(request)
    
    # 清洁内容应该通过
    assert result.is_safe is True
    assert result.result == "pass"


@pytest.mark.asyncio
async def test_add_sensitive_words(db: AsyncSession):
    """测试添加敏感词"""
    service = ContentModerationService(db)
    
    service.add_sensitive_words("custom", ["word1", "word2"])
    words = service.get_sensitive_words("custom")
    
    assert "word1" in words["custom"]
    assert "word2" in words["custom"]


@pytest.mark.asyncio
async def test_remove_sensitive_words(db: AsyncSession):
    """测试移除敏感词"""
    service = ContentModerationService(db)
    
    service.add_sensitive_words("custom", ["word1", "word2"])
    service.remove_sensitive_words("custom", ["word1"])
    
    words = service.get_sensitive_words("custom")
    assert "word1" not in words["custom"]
    assert "word2" in words["custom"]


@pytest.mark.asyncio
async def test_get_all_sensitive_words(db: AsyncSession):
    """测试获取所有敏感词"""
    service = ContentModerationService(db)
    
    words = service.get_sensitive_words()
    assert isinstance(words, dict)
    assert len(words) > 0  # 应该有默认的敏感词分类
