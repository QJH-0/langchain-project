"""MCP Client 单元测试"""

import asyncio
import pytest
from unittest.mock import Mock, AsyncMock, patch, MagicMock
from wxai.services.mcp_client import MCPClient, MCPClientPool
from wxai.models.mcp import TransportType, AuthType
from langchain_core.tools import BaseTool


@pytest.fixture
def mcp_config():
    """MCP 配置 fixture"""
    return {
        "transport_type": TransportType.HTTP,
        "url": "http://localhost:8080",
        "command": None,
        "env_vars": {},
        "auth_type": AuthType.NONE,
        "auth_config": {}
    }


@pytest.fixture
def mcp_client(mcp_config):
    """MCP Client fixture"""
    return MCPClient(server_id=1, config=mcp_config)


class TestMCPClient:
    """MCP Client 测试"""

    @pytest.mark.asyncio
    async def test_initialization(self, mcp_client):
        """测试初始化"""
        assert mcp_client.server_id == 1
        assert mcp_client.transport_type == TransportType.HTTP
        assert mcp_client._mcp_client is None
        assert not mcp_client._connected

    @pytest.mark.asyncio
    async def test_connect_success(self, mcp_config):
        """测试成功连接"""
        with patch('wxai.services.mcp_client.MultiServerMCPClient') as mock_client_class:
            mock_client = AsyncMock()
            mock_client.get_tools = AsyncMock(return_value=[])
            mock_client_class.return_value = mock_client
            
            client = MCPClient(server_id=1, config=mcp_config)
            result = await client.connect()
            
            assert result is True
            assert client._connected is True
            mock_client.get_tools.assert_called_once()

    @pytest.mark.asyncio
    async def test_connect_failure(self, mcp_config):
        """测试连接失败"""
        with patch('wxai.services.mcp_client.MultiServerMCPClient') as mock_client_class:
            mock_client_class.side_effect = Exception("Connection failed")
            
            client = MCPClient(server_id=1, config=mcp_config)
            result = await client.connect()
            
            assert result is False
            assert client._connected is False

    @pytest.mark.asyncio
    async def test_list_tools(self, mcp_config):
        """测试获取工具列表"""
        mock_tool = Mock(spec=BaseTool)
        mock_tool.name = "test_tool"
        mock_tool.description = "Test tool"
        mock_tool.args_schema = None
        
        with patch('wxai.services.mcp_client.MultiServerMCPClient') as mock_client_class:
            mock_client = AsyncMock()
            mock_client.get_tools = AsyncMock(return_value=[mock_tool])
            mock_client_class.return_value = mock_client
            
            client = MCPClient(server_id=1, config=mcp_config)
            await client.connect()
            
            tools = await client.list_tools()
            
            assert len(tools) == 1
            assert tools[0]["name"] == "test_tool"
            assert tools[0]["description"] == "Test tool"

    @pytest.mark.asyncio
    async def test_call_tool_success(self, mcp_config):
        """测试成功调用工具"""
        mock_tool = Mock(spec=BaseTool)
        mock_tool.name = "test_tool"
        mock_tool.arun = AsyncMock(return_value={"result": "success"})
        
        with patch('wxai.services.mcp_client.MultiServerMCPClient') as mock_client_class:
            mock_client = AsyncMock()
            mock_client.get_tools = AsyncMock(return_value=[mock_tool])
            mock_client_class.return_value = mock_client
            
            client = MCPClient(server_id=1, config=mcp_config)
            await client.connect()
            
            result = await client.call_tool("test_tool", {"param": "value"})
            
            assert result["success"] is True
            assert result["result"] == {"result": "success"}

    @pytest.mark.asyncio
    async def test_call_tool_not_found(self, mcp_config):
        """测试工具不存在"""
        mock_tool = Mock(spec=BaseTool)
        mock_tool.name = "other_tool"
        
        with patch('wxai.services.mcp_client.MultiServerMCPClient') as mock_client_class:
            mock_client = AsyncMock()
            mock_client.get_tools = AsyncMock(return_value=[mock_tool])
            mock_client_class.return_value = mock_client
            
            client = MCPClient(server_id=1, config=mcp_config)
            await client.connect()
            
            result = await client.call_tool("test_tool", {"param": "value"})
            
            assert result["success"] is False
            assert result["error"] == "tool_not_found"

    @pytest.mark.asyncio
    async def test_call_tool_timeout(self, mcp_config):
        """测试工具调用超时"""
        mock_tool = Mock(spec=BaseTool)
        mock_tool.name = "test_tool"
        mock_tool.arun = AsyncMock(side_effect=asyncio.TimeoutError)
        
        with patch('wxai.services.mcp_client.MultiServerMCPClient') as mock_client_class:
            mock_client = AsyncMock()
            mock_client.get_tools = AsyncMock(return_value=[mock_tool])
            mock_client_class.return_value = mock_client
            
            client = MCPClient(server_id=1, config=mcp_config)
            await client.connect()
            
            result = await client.call_tool("test_tool", {"param": "value"}, timeout=1)
            
            assert result["success"] is False
            assert result["error"] == "timeout"

    @pytest.mark.asyncio
    async def test_health_check_success(self, mcp_config):
        """测试健康检查成功"""
        mock_tool = Mock(spec=BaseTool)
        
        with patch('wxai.services.mcp_client.MultiServerMCPClient') as mock_client_class:
            mock_client = AsyncMock()
            mock_client.get_tools = AsyncMock(return_value=[mock_tool])
            mock_client_class.return_value = mock_client
            
            client = MCPClient(server_id=1, config=mcp_config)
            result = await client.health_check()
            
            assert result is True

    @pytest.mark.asyncio
    async def test_health_check_no_tools(self, mcp_config):
        """测试健康检查无工具"""
        with patch('wxai.services.mcp_client.MultiServerMCPClient') as mock_client_class:
            mock_client = AsyncMock()
            mock_client.get_tools = AsyncMock(return_value=[])
            mock_client_class.return_value = mock_client
            
            client = MCPClient(server_id=1, config=mcp_config)
            result = await client.health_check()
            
            assert result is False

    @pytest.mark.asyncio
    async def test_disconnect(self, mcp_config):
        """测试断开连接"""
        with patch('wxai.services.mcp_client.MultiServerMCPClient') as mock_client_class:
            mock_client = AsyncMock()
            mock_client.get_tools = AsyncMock(return_value=[])
            mock_client_class.return_value = mock_client
            
            client = MCPClient(server_id=1, config=mcp_config)
            await client.connect()
            await client.disconnect()
            
            assert not client._connected
            assert client._mcp_client is None


class TestMCPClientPool:
    """MCP Client Pool 测试"""

    @pytest.fixture
    def client_pool(self):
        """Client Pool fixture"""
        return MCPClientPool(max_size=5)

    @pytest.mark.asyncio
    async def test_initialization(self, client_pool):
        """测试初始化"""
        assert client_pool.max_size == 5
        assert client_pool.size == 0

    @pytest.mark.asyncio
    async def test_get_client(self, client_pool, mcp_config):
        """测试获取客户端"""
        with patch.object(MCPClient, 'connect', new_callable=AsyncMock, return_value=True):
            client = await client_pool.get_client(1, mcp_config)
            assert client is not None
            assert client_pool.size == 1

    @pytest.mark.asyncio
    async def test_get_client_cached(self, client_pool, mcp_config):
        """测试获取缓存的客户端"""
        with patch.object(MCPClient, 'connect', new_callable=AsyncMock, return_value=True):
            client1 = await client_pool.get_client(1, mcp_config)
            client2 = await client_pool.get_client(1, mcp_config)
            assert client1 is client2
            assert client_pool.size == 1

    @pytest.mark.asyncio
    async def test_remove_client(self, client_pool, mcp_config):
        """测试移除客户端"""
        with patch.object(MCPClient, 'connect', new_callable=AsyncMock, return_value=True):
            await client_pool.get_client(1, mcp_config)
            await client_pool.remove_client(1)
            assert client_pool.size == 0

    @pytest.mark.asyncio
    async def test_pool_max_size(self, client_pool, mcp_config):
        """测试连接池最大大小"""
        with patch.object(MCPClient, 'connect', new_callable=AsyncMock, return_value=True):
            # 添加超过最大大小的客户端
            for i in range(10):
                await client_pool.get_client(i, mcp_config)

            # 连接池大小应该不超过最大值
            assert client_pool.size <= client_pool.max_size

    @pytest.mark.asyncio
    async def test_close_all(self, client_pool, mcp_config):
        """测试关闭所有连接"""
        with patch.object(MCPClient, 'connect', new_callable=AsyncMock, return_value=True):
            await client_pool.get_client(1, mcp_config)
            await client_pool.get_client(2, mcp_config)
            await client_pool.close_all()
            assert client_pool.size == 0


class TestGlobalClientPool:
    """全局客户端池测试"""

    @pytest.mark.asyncio
    async def test_get_global_pool(self):
        """测试获取全局连接池"""
        from wxai.services.mcp_client import get_mcp_client_pool
        pool = get_mcp_client_pool()
        assert pool is not None
        assert pool.max_size == 10

    @pytest.mark.asyncio
    async def test_close_global_pool(self):
        """测试关闭全局连接池"""
        from wxai.services.mcp_client import get_mcp_client_pool, close_mcp_client_pool
        pool = get_mcp_client_pool()
        await close_mcp_client_pool()
        # 重新获取应该创建新的连接池
        new_pool = get_mcp_client_pool()
        assert new_pool is not pool
