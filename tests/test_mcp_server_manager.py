"""MCP Server Manager 单元测试"""

import pytest
from datetime import datetime, timezone
from sqlalchemy.ext.asyncio import AsyncSession
from unittest.mock import Mock, AsyncMock, patch

from wxai.services.mcp_server_manager import MCPServerManager
from wxai.models.mcp import MCPServerConfig, TransportType, ServerStatus


@pytest.fixture
def db_session():
    """数据库会话 fixture"""
    return AsyncMock(spec=AsyncSession)


@pytest.fixture
def server_manager(db_session):
    """Server Manager fixture"""
    return MCPServerManager(db_session)


class TestMCPServerManager:
    """MCP Server Manager 测试"""

    @pytest.mark.asyncio
    async def test_create_server(self, server_manager, db_session):
        """测试创建 Server"""
        server_data = {
            "name": "Test Server",
            "transport_type": TransportType.HTTP,
            "url": "http://localhost:8080",
            "description": "Test description"
        }

        with patch.object(db_session, 'commit', new_callable=AsyncMock):
            with patch.object(db_session, 'refresh', new_callable=AsyncMock):
                server = await server_manager.create_server(**server_data)
                assert server.name == "Test Server"
                assert server.transport_type == TransportType.HTTP
                assert server.status == ServerStatus.INACTIVE

    @pytest.mark.asyncio
    async def test_get_server(self, server_manager, db_session):
        """测试获取 Server"""
        mock_server = MCPServerConfig(
            id=1,
            name="Test Server",
            transport_type=TransportType.HTTP,
            status=ServerStatus.ACTIVE
        )

        with patch.object(db_session, 'execute', new_callable=AsyncMock) as mock_execute:
            mock_execute.return_value.scalar_one_or_none.return_value = mock_server
            server = await server_manager.get_server(1)
            assert server is not None
            assert server.id == 1

    @pytest.mark.asyncio
    async def test_list_servers(self, server_manager, db_session):
        """测试列出 Server"""
        mock_servers = [
            MCPServerConfig(id=1, name="Server 1", transport_type=TransportType.HTTP),
            MCPServerConfig(id=2, name="Server 2", transport_type=TransportType.STDIO)
        ]

        with patch.object(db_session, 'execute', new_callable=AsyncMock) as mock_execute:
            mock_execute.return_value.scalars.return_value.all.return_value = mock_servers
            servers = await server_manager.list_servers()
            assert len(servers) == 2

    @pytest.mark.asyncio
    async def test_update_server(self, server_manager, db_session):
        """测试更新 Server"""
        mock_server = MCPServerConfig(
            id=1,
            name="Old Name",
            transport_type=TransportType.HTTP,
            status=ServerStatus.ACTIVE
        )

        with patch.object(db_session, 'execute', new_callable=AsyncMock) as mock_execute:
            mock_execute.return_value.scalar_one_or_none.return_value = mock_server
            with patch.object(db_session, 'commit', new_callable=AsyncMock):
                with patch.object(db_session, 'refresh', new_callable=AsyncMock):
                    server = await server_manager.update_server(1, name="New Name")
                    assert server.name == "New Name"

    @pytest.mark.asyncio
    async def test_delete_server(self, server_manager, db_session):
        """测试删除 Server"""
        mock_server = MCPServerConfig(id=1, name="Test Server")

        with patch.object(db_session, 'execute', new_callable=AsyncMock) as mock_execute:
            mock_execute.return_value.scalar_one_or_none.return_value = mock_server
            with patch.object(db_session, 'delete', new_callable=AsyncMock):
                with patch.object(db_session, 'commit', new_callable=AsyncMock):
                    with patch('wxai.services.mcp_server_manager.get_mcp_client_pool') as mock_pool:
                        mock_pool.return_value.remove_client = AsyncMock()
                        success = await server_manager.delete_server(1)
                        assert success is True

    @pytest.mark.asyncio
    async def test_enable_server(self, server_manager, db_session):
        """测试启用 Server"""
        mock_server = MCPServerConfig(id=1, name="Test Server", is_enabled=False)

        with patch.object(db_session, 'execute', new_callable=AsyncMock) as mock_execute:
            mock_execute.return_value.scalar_one_or_none.return_value = mock_server
            with patch.object(db_session, 'commit', new_callable=AsyncMock):
                success = await server_manager.enable_server(1)
                assert success is True
                assert mock_server.is_enabled is True

    @pytest.mark.asyncio
    async def test_disable_server(self, server_manager, db_session):
        """测试禁用 Server"""
        mock_server = MCPServerConfig(id=1, name="Test Server", is_enabled=True)

        with patch.object(db_session, 'execute', new_callable=AsyncMock) as mock_execute:
            mock_execute.return_value.scalar_one_or_none.return_value = mock_server
            with patch.object(db_session, 'commit', new_callable=AsyncMock):
                with patch('wxai.services.mcp_server_manager.get_mcp_client_pool') as mock_pool:
                    mock_pool.return_value.remove_client = AsyncMock()
                    success = await server_manager.disable_server(1)
                    assert success is True
                    assert mock_server.is_enabled is False

    @pytest.mark.asyncio
    async def test_connect_server(self, server_manager, db_session):
        """测试连接 Server"""
        mock_server = MCPServerConfig(
            id=1,
            name="Test Server",
            transport_type=TransportType.HTTP,
            url="http://localhost:8080",
            is_enabled=True
        )

        with patch.object(db_session, 'execute', new_callable=AsyncMock) as mock_execute:
            mock_execute.return_value.scalar_one_or_none.return_value = mock_server
            with patch.object(db_session, 'commit', new_callable=AsyncMock):
                with patch.object(server_manager.registry, 'discover_tools', new_callable=AsyncMock) as mock_discover:
                    mock_discover.return_value = [{"name": "tool1"}]
                    success = await server_manager.connect_server(1)
                    assert success is True
                    assert mock_server.status == ServerStatus.ACTIVE

    @pytest.mark.asyncio
    async def test_disconnect_server(self, server_manager, db_session):
        """测试断开 Server 连接"""
        mock_server = MCPServerConfig(id=1, name="Test Server")

        with patch.object(db_session, 'execute', new_callable=AsyncMock) as mock_execute:
            mock_execute.return_value.scalar_one_or_none.return_value = mock_server
            with patch.object(db_session, 'commit', new_callable=AsyncMock):
                with patch('wxai.services.mcp_server_manager.get_mcp_client_pool') as mock_pool:
                    mock_pool.return_value.remove_client = AsyncMock()
                    success = await server_manager.disconnect_server(1)
                    assert success is True
                    assert mock_server.status == ServerStatus.INACTIVE

    @pytest.mark.asyncio
    async def test_get_server_status(self, server_manager, db_session):
        """测试获取 Server 状态"""
        mock_server = MCPServerConfig(
            id=1,
            name="Test Server",
            status=ServerStatus.ACTIVE,
            total_tools=5,
            last_health_check=datetime.now(timezone.utc)
        )

        with patch.object(db_session, 'execute', new_callable=AsyncMock) as mock_execute:
            mock_execute.return_value.scalar_one_or_none.return_value = mock_server
            mock_execute.return_value.scalars.return_value.all.return_value = []
            status = await server_manager.get_server_status(1)
            assert status is not None
            assert status["id"] == 1
            assert status["status"] == "active"
