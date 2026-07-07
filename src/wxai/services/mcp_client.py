"""MCP Client - 使用 langchain-mcp-adapters 的标准实现"""

import asyncio
from typing import Dict, Any, Optional, List
from langchain_mcp_adapters.client import MultiServerMCPClient
from langchain_mcp_adapters.sessions import Connection, StreamableHttpConnection, StdIOConnection
from langchain_core.tools import BaseTool
import structlog

from wxai.models.mcp import TransportType, AuthType

logger = structlog.get_logger(__name__)


class MCPClient:
    """MCP 客户端 - 使用 langchain-mcp-adapters"""

    def __init__(self, server_id: int, config: Dict[str, Any]):
        """
        初始化 MCP 客户端

        Args:
            server_id: Server ID
            config: Server 配置，包含 transport_type, url, command, auth_type, auth_config 等
        """
        self.server_id = server_id
        self.config = config
        self._mcp_client: Optional[MultiServerMCPClient] = None
        self._tools: List[BaseTool] = []
        self._connected = False

    async def connect(self) -> bool:
        """连接到 MCP Server"""
        try:
            # 构建连接配置
            connection = self._build_connection()
            
            # 初始化 MCP 客户端
            connections = {str(self.server_id): connection}
            self._mcp_client = MultiServerMCPClient(connections)
            
            # 获取工具列表
            self._tools = await self._mcp_client.get_tools()
            self._connected = True
            
            logger.info(
                "MCP client connected successfully",
                server_id=self.server_id,
                tools_count=len(self._tools)
            )
            return True
            
        except Exception as e:
            logger.error("Failed to connect to MCP server", server_id=self.server_id, error=str(e))
            self._connected = False
            return False

    def _build_connection(self) -> Connection:
        """
        构建 MCP 连接配置

        Returns:
            Connection 对象
        """
        transport_type = self.config.get("transport_type")
        auth_type = self.config.get("auth_type", AuthType.NONE)
        auth_config = self.config.get("auth_config", {})

        headers = self._build_auth_headers(auth_type, auth_config)

        if transport_type == TransportType.STDIO:
            # StdIO 连接
            command = self.config.get("command")
            env_vars = self.config.get("env_vars", {})
            return StdIOConnection(
                transport="stdio",
                command=command,
                env=env_vars
            )
        elif transport_type == TransportType.HTTP:
            # HTTP 连接
            url = self.config.get("url")
            return StreamableHttpConnection(
                transport="streamable_http",
                url=url,
                headers=headers
            )
        elif transport_type == TransportType.SSE:
            # SSE 连接
            url = self.config.get("url")
            return StreamableHttpConnection(
                transport="streamable_http",
                url=url,
                headers=headers
            )
        else:
            raise ValueError(f"Unsupported transport type: {transport_type}")

    def _build_auth_headers(self, auth_type: AuthType, auth_config: Dict[str, Any]) -> Dict[str, str]:
        """
        构建认证头

        Args:
            auth_type: 认证类型
            auth_config: 认证配置

        Returns:
            认证头字典
        """
        headers = {}

        if auth_type == AuthType.BEARER_TOKEN:
            token = auth_config.get("token")
            if token:
                headers["Authorization"] = f"Bearer {token}"
        elif auth_type == AuthType.API_KEY:
            api_key = auth_config.get("api_key")
            if api_key:
                headers["X-API-Key"] = api_key
        elif auth_type == AuthType.BASIC_AUTH:
            username = auth_config.get("username")
            password = auth_config.get("password")
            if username and password:
                import base64
                credentials = base64.b64encode(f"{username}:{password}".encode()).decode()
                headers["Authorization"] = f"Basic {credentials}"

        return headers

    async def disconnect(self):
        """断开连接"""
        if self._mcp_client:
            # langchain-mcp-adapters 的客户端会自动管理连接
            self._mcp_client = None
        self._tools = []
        self._connected = False
        logger.info("Disconnected from MCP server", server_id=self.server_id)

    async def list_tools(self) -> List[Dict[str, Any]]:
        """
        获取工具列表

        Returns:
            工具列表（字典格式）
        """
        if not self._connected:
            await self.connect()

        try:
            # 将 LangChain BaseTool 转换为字典格式
            tools = []
            for tool in self._tools:
                tools.append({
                    "name": tool.name,
                    "description": tool.description,
                    "inputSchema": tool.args_schema.schema() if tool.args_schema else {}
                })
            return tools
        except Exception as e:
            logger.error("Failed to list tools", server_id=self.server_id, error=str(e))
            return []

    async def call_tool(
        self,
        tool_name: str,
        arguments: Dict[str, Any],
        timeout: int = 30
    ) -> Dict[str, Any]:
        """
        调用工具

        Args:
            tool_name: 工具名称
            arguments: 工具参数
            timeout: 超时时间（秒）

        Returns:
            工具调用结果
        """
        if not self._connected:
            await self.connect()

        try:
            # 查找工具
            tool = None
            for t in self._tools:
                if t.name == tool_name:
                    tool = t
                    break

            if not tool:
                return {
                    "error": "tool_not_found",
                    "tool_name": tool_name,
                    "message": f"Tool not found: {tool_name}"
                }

            # 调用工具（带超时）
            result = await asyncio.wait_for(
                self._arun_tool(tool, arguments),
                timeout=timeout
            )

            return {
                "success": True,
                "result": result,
                "tool_name": tool_name
            }

        except asyncio.TimeoutError:
            logger.error("Tool call timeout", server_id=self.server_id, tool_name=tool_name, timeout=timeout)
            return {
                "success": False,
                "error": "timeout",
                "tool_name": tool_name,
                "message": f"Tool call timed out after {timeout}s"
            }
        except Exception as e:
            logger.error("Tool call failed", server_id=self.server_id, tool_name=tool_name, error=str(e))
            return {
                "success": False,
                "error": "call_failed",
                "tool_name": tool_name,
                "message": str(e)
            }

    async def _arun_tool(self, tool: BaseTool, arguments: Dict[str, Any]) -> Any:
        """
        异步运行工具

        Args:
            tool: LangChain 工具
            arguments: 参数

        Returns:
            工具执行结果
        """
        # LangChain 工具可能是同步或异步的
        if asyncio.iscoroutinefunction(tool.arun):
            return await tool.arun(**arguments)
        else:
            # 同步工具在线程池中运行
            loop = asyncio.get_event_loop()
            return await loop.run_in_executor(None, tool.run, **arguments)

    async def health_check(self) -> bool:
        """
        健康检查

        Returns:
            是否健康
        """
        try:
            if not self._connected:
                await self.connect()

            # 检查工具列表非空
            if len(self._tools) == 0:
                logger.warning("No tools available", server_id=self.server_id)
                return False

            # 尝试调用一个简单的工具（如果存在）
            # 这里只检查连接状态，不实际调用工具
            return True

        except Exception as e:
            logger.error("Health check failed", server_id=self.server_id, error=str(e))
            return False

    @property
    def is_connected(self) -> bool:
        """是否已连接"""
        return self._connected

    @property
    def tools(self) -> List[BaseTool]:
        """获取 LangChain 工具列表"""
        return self._tools


class MCPClientPool:
    """MCP 客户端连接池"""

    def __init__(self, max_size: int = 10):
        """
        初始化连接池

        Args:
            max_size: 最大连接数
        """
        self.max_size = max_size
        self._pool: Dict[int, MCPClient] = {}
        self._lock = asyncio.Lock()

    async def get_client(self, server_id: int, config: Dict[str, Any]) -> MCPClient:
        """
        获取客户端

        Args:
            server_id: Server ID
            config: Server 配置

        Returns:
            MCP 客户端实例
        """
        async with self._lock:
            if server_id in self._pool:
                client = self._pool[server_id]
                if client.is_connected:
                    return client
                else:
                    # 连接已断开，重新连接
                    await client.connect()
                    return client
            else:
                # 创建新连接
                if len(self._pool) >= self.max_size:
                    # 连接池已满，移除最旧的连接
                    oldest_id = next(iter(self._pool))
                    await self._pool[oldest_id].disconnect()
                    del self._pool[oldest_id]

                client = MCPClient(server_id, config)
                await client.connect()
                self._pool[server_id] = client
                return client

    async def remove_client(self, server_id: int):
        """
        移除客户端

        Args:
            server_id: Server ID
        """
        async with self._lock:
            if server_id in self._pool:
                await self._pool[server_id].disconnect()
                del self._pool[server_id]

    async def close_all(self):
        """关闭所有连接"""
        async with self._lock:
            for client in self._pool.values():
                await client.disconnect()
            self._pool.clear()

    @property
    def size(self) -> int:
        """当前连接数"""
        return len(self._pool)


# 全局连接池实例
_mcp_client_pool: Optional[MCPClientPool] = None


def get_mcp_client_pool() -> MCPClientPool:
    """获取全局 MCP 客户端连接池"""
    global _mcp_client_pool
    if _mcp_client_pool is None:
        _mcp_client_pool = MCPClientPool(max_size=10)
    return _mcp_client_pool


async def close_mcp_client_pool():
    """关闭全局 MCP 客户端连接池"""
    global _mcp_client_pool
    if _mcp_client_pool:
        await _mcp_client_pool.close_all()
        _mcp_client_pool = None
