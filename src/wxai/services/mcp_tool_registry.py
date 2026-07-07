"""MCP 工具注册服务 - 自动发现、缓存、健康检查"""

import asyncio
from datetime import datetime, timedelta, timezone
from typing import Dict, Any, Optional, List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
import structlog

from wxai.models.mcp import MCPServerConfig, MCPToolRegistration, ServerStatus
from wxai.services.mcp_client import get_mcp_client_pool
from wxai.core.config import settings

logger = structlog.get_logger(__name__)


class MCPToolRegistry:
    """MCP 工具注册服务"""

    def __init__(self, db: AsyncSession):
        self.db = db
        self._cache: Dict[int, List[Dict[str, Any]]] = {}
        self._cache_ttl = timedelta(minutes=30)  # 缓存 30 分钟

    async def discover_tools(self, server_id: int) -> List[Dict[str, Any]]:
        """
        自动发现工具

        Args:
            server_id: Server ID

        Returns:
            工具列表
        """
        # 检查缓存
        if server_id in self._cache:
            cached_data = self._cache[server_id]
            if datetime.now(timezone.utc) < cached_data["expires_at"]:
                logger.debug("Using cached tools", server_id=server_id)
                return cached_data["tools"]

        # 从数据库获取 Server 配置
        result = await self.db.execute(
            select(MCPServerConfig).where(MCPServerConfig.id == server_id)
        )
        server = result.scalar_one_or_none()

        if not server:
            logger.error("Server not found", server_id=server_id)
            return []

        # 获取 MCP 客户端
        pool = get_mcp_client_pool()
        config = {
            "transport_type": server.transport_type.value,
            "command": server.command,
            "url": server.url,
            "env_vars": server.env_vars,
            "auth_type": server.auth_type.value,
            "auth_config": server.auth_config
        }
        client = await pool.get_client(server_id, config)

        # 调用 MCP 获取工具列表
        try:
            tools = await client.list_tools()

            # 更新数据库
            await self._update_tool_registrations(server_id, tools)

            # 更新缓存
            self._cache[server_id] = {
                "tools": tools,
                "expires_at": datetime.now(timezone.utc) + self._cache_ttl
            }

            # 更新 Server 统计
            server.total_tools = len(tools)
            server.last_health_check = datetime.now(timezone.utc)
            server.status = ServerStatus.ACTIVE
            server.last_error = None
            await self.db.commit()

            logger.info("Tools discovered successfully", server_id=server_id, count=len(tools))
            return tools

        except Exception as e:
            logger.error("Failed to discover tools", server_id=server_id, error=str(e))

            # 更新 Server 状态
            server.status = ServerStatus.ERROR
            server.last_error = str(e)
            server.last_health_check = datetime.now(timezone.utc)
            await self.db.commit()

            return []

    async def _update_tool_registrations(self, server_id: int, tools: List[Dict[str, Any]]):
        """
        更新工具注册信息

        Args:
            server_id: Server ID
            tools: 工具列表
        """
        # 获取现有工具
        result = await self.db.execute(
            select(MCPToolRegistration).where(
                MCPToolRegistration.server_id == server_id
            )
        )
        existing_tools = {t.tool_name: t for t in result.scalars().all()}

        # 更新或创建工具
        for tool in tools:
            tool_name = tool.get("name")
            if tool_name in existing_tools:
                # 更新现有工具
                registration = existing_tools[tool_name]
                registration.tool_description = tool.get("description")
                registration.tool_schema = tool.get("inputSchema", {})
                registration.is_active = True
                registration.updated_at = datetime.now(timezone.utc)
            else:
                # 创建新工具
                registration = MCPToolRegistration(
                    server_id=server_id,
                    tool_name=tool_name,
                    tool_description=tool.get("description"),
                    tool_schema=tool.get("inputSchema", {}),
                    is_active=True,
                    discovered_at=datetime.now(timezone.utc)
                )
                self.db.add(registration)

        # 标记不活跃的工具
        current_tool_names = {t.get("name") for t in tools}
        for tool_name, registration in existing_tools.items():
            if tool_name not in current_tool_names:
                registration.is_active = False

        await self.db.commit()

    async def get_tools(self, server_id: int, active_only: bool = True) -> List[MCPToolRegistration]:
        """
        获取工具列表

        Args:
            server_id: Server ID
            active_only: 是否只返回活跃工具

        Returns:
            工具注册列表
        """
        query = select(MCPToolRegistration).where(
            MCPToolRegistration.server_id == server_id
        )

        if active_only:
            query = query.where(MCPToolRegistration.is_active == True)

        query = query.order_by(MCPToolRegistration.tool_name)

        result = await self.db.execute(query)
        return result.scalars().all()

    async def get_tool_by_name(
        self,
        server_id: int,
        tool_name: str
    ) -> Optional[MCPToolRegistration]:
        """
        根据名称获取工具

        Args:
            server_id: Server ID
            tool_name: 工具名称

        Returns:
            工具注册信息
        """
        result = await self.db.execute(
            select(MCPToolRegistration).where(
                and_(
                    MCPToolRegistration.server_id == server_id,
                    MCPToolRegistration.tool_name == tool_name,
                    MCPToolRegistration.is_active == True
                )
            )
        )
        return result.scalar_one_or_none()

    async def health_check(self, server_id: int) -> bool:
        """
        健康检查

        Args:
            server_id: Server ID

        Returns:
            是否健康
        """
        try:
            # 尝试发现工具
            tools = await self.discover_tools(server_id)
            # 检查工具列表非空
            if len(tools) == 0:
                logger.warning("Health check failed: no tools available", server_id=server_id)
                return False
            return True
        except Exception as e:
            logger.error("Health check failed", server_id=server_id, error=str(e))
            return False

    async def invalidate_cache(self, server_id: int):
        """
        使缓存失效

        Args:
            server_id: Server ID
        """
        if server_id in self._cache:
            del self._cache[server_id]
            logger.info("Cache invalidated", server_id=server_id)

    async def clear_cache(self):
        """清空所有缓存"""
        self._cache.clear()
        logger.info("All cache cleared")


class MCPHealthChecker:
    """MCP 健康检查器 - 定期检查所有 Server 的健康状态"""

    def __init__(self, db: AsyncSession, check_interval: int = 300):
        """
        初始化健康检查器

        Args:
            db: 数据库会话
            check_interval: 检查间隔（秒），默认 5 分钟
        """
        self.db = db
        self.check_interval = check_interval
        self._running = False
        self._task: Optional[asyncio.Task] = None

    async def start(self):
        """启动健康检查"""
        if self._running:
            return

        self._running = True
        self._task = asyncio.create_task(self._check_loop())
        logger.info("Health checker started", interval=self.check_interval)

    async def stop(self):
        """停止健康检查"""
        if not self._running:
            return

        self._running = False
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
        logger.info("Health checker stopped")

    async def _check_loop(self):
        """健康检查循环"""
        while self._running:
            try:
                await self._check_all_servers()
                await asyncio.sleep(self.check_interval)
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error("Health check loop error", error=str(e))
                await asyncio.sleep(self.check_interval)

    async def _check_all_servers(self):
        """检查所有启用的 Server"""
        result = await self.db.execute(
            select(MCPServerConfig).where(
                and_(
                    MCPServerConfig.is_enabled == True,
                    MCPServerConfig.status != ServerStatus.CONNECTING
                )
            )
        )
        servers = result.scalars().all()

        registry = MCPToolRegistry(self.db)

        for server in servers:
            try:
                # 更新状态为连接中
                server.status = ServerStatus.CONNECTING
                await self.db.commit()

                # 执行健康检查
                is_healthy = await registry.health_check(server.id)

                # 更新状态
                if is_healthy:
                    server.status = ServerStatus.ACTIVE
                else:
                    server.status = ServerStatus.ERROR

                await self.db.commit()

            except Exception as e:
                logger.error("Server health check failed", server_id=server.id, error=str(e))
                server.status = ServerStatus.ERROR
                server.last_error = str(e)
                await self.db.commit()
