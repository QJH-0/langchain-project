"""聊天服务单元测试"""

import pytest
from datetime import datetime
from unittest.mock import AsyncMock, MagicMock, patch
from sqlalchemy.ext.asyncio import AsyncSession

from wxai.services.chat_service import ChatService, QuotaManager


@pytest.fixture
def mock_redis():
    """Mock Redis客户端"""
    redis = AsyncMock()
    return redis


@pytest.fixture
def mock_db():
    """Mock数据库会话"""
    db = AsyncMock(spec=AsyncSession)
    return db


@pytest.mark.asyncio
async def test_quota_manager_get_daily_quota(mock_redis, mock_db):
    """测试获取每日额度"""
    quota_manager = QuotaManager(mock_redis, mock_db)
    
    quota = await quota_manager.get_daily_quota("user123", "user")
    assert quota == 1000
    
    admin_quota = await quota_manager.get_daily_quota("admin123", "admin")
    assert admin_quota == 10000


@pytest.mark.asyncio
async def test_quota_manager_get_daily_usage(mock_redis, mock_db):
    """测试获取每日使用量"""
    mock_redis.get.return_value = "500"
    
    quota_manager = QuotaManager(mock_redis, mock_db)
    usage = await quota_manager.get_daily_usage("user123")
    
    assert usage == 500
    mock_redis.get.assert_called_once()


@pytest.mark.asyncio
async def test_quota_manager_increment_usage(mock_redis, mock_db):
    """测试增加使用量"""
    mock_redis.incrby.return_value = 501
    mock_redis.expire.return_value = True
    mock_db.execute.return_value = AsyncMock(scalar_one_or_none=AsyncMock(return_value=None))
    mock_db.add = MagicMock()
    mock_db.commit = AsyncMock()
    
    quota_manager = QuotaManager(mock_redis, mock_db)
    new_usage = await quota_manager.increment_usage("user123", "user", 1)
    
    assert new_usage == 501
    mock_redis.incrby.assert_called_once()
    mock_redis.expire.assert_called_once()


@pytest.mark.asyncio
async def test_quota_manager_check_quota(mock_redis, mock_db):
    """测试检查额度"""
    mock_redis.get.return_value = "500"
    
    quota_manager = QuotaManager(mock_redis, mock_db)
    has_quota = await quota_manager.check_quota("user123", "user", 100)
    
    assert has_quota is True  # 500 + 100 < 1000


@pytest.mark.asyncio
async def test_quota_manager_check_quota_exceeded(mock_redis, mock_db):
    """测试额度不足"""
    mock_redis.get.return_value = "950"
    
    quota_manager = QuotaManager(mock_redis, mock_db)
    has_quota = await quota_manager.check_quota("user123", "user", 100)
    
    assert has_quota is False  # 950 + 100 > 1000


@pytest.mark.asyncio
async def test_chat_service_create_session(mock_db, mock_redis):
    """测试创建聊天会话"""
    from wxai.schemas.search import ChatSessionCreate
    from wxai.models.search import SearchSession
    
    chat_service = ChatService(mock_db, mock_redis)
    
    # Mock数据库操作
    mock_db.add = MagicMock()
    mock_db.commit = AsyncMock()
    mock_db.refresh = AsyncMock()
    
    session_data = ChatSessionCreate(title="测试会话")
    session = await chat_service.create_session("user123", session_data)
    
    assert session is not None
    mock_db.add.assert_called_once()
    mock_db.commit.assert_called_once()


@pytest.mark.asyncio
async def test_chat_service_get_session(mock_db, mock_redis):
    """测试获取聊天会话"""
    from wxai.models.search import SearchSession
    
    chat_service = ChatService(mock_db, mock_redis)
    
    # Mock查询结果
    mock_session = SearchSession(
        id=1,
        user_id="user123",
        session_id="test-session-id",
        title="测试会话",
        total_messages=5,
        total_tokens=1000,
        is_active=True,
        is_deleted=False,
        created_at=datetime.utcnow(),
        updated_at=datetime.utcnow()
    )
    
    mock_result = AsyncMock()
    mock_result.scalar_one_or_none.return_value = mock_session
    mock_db.execute.return_value = mock_result
    
    session = await chat_service.get_session("test-session-id")
    
    assert session is not None
    assert session.session_id == "test-session-id"


@pytest.mark.asyncio
async def test_chat_service_delete_session(mock_db, mock_redis):
    """测试删除聊天会话"""
    from wxai.models.search import SearchSession
    
    chat_service = ChatService(mock_db, mock_redis)
    
    # Mock查询结果
    mock_session = SearchSession(
        id=1,
        user_id="user123",
        session_id="test-session-id",
        title="测试会话",
        total_messages=5,
        total_tokens=1000,
        is_active=True,
        is_deleted=False,
        created_at=datetime.utcnow(),
        updated_at=datetime.utcnow()
    )
    
    mock_result = AsyncMock()
    mock_result.scalar_one_or_none.return_value = mock_session
    mock_db.execute.return_value = mock_result
    mock_db.commit = AsyncMock()
    
    success = await chat_service.delete_session("test-session-id")
    
    assert success is True
    assert mock_session.is_deleted is True
    assert mock_session.is_active is False
    mock_db.commit.assert_called_once()
