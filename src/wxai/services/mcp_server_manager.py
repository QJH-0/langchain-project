"""MCP Server 管理服务 - CRUD、状态监控、自动重连"""

from datetime import datetime, timezone
from typing import Dict, Any, Optional, List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, or_
import structlog

from wxai.models.mcp import MCPServerConfig, MCPToolRegistration, TransportType, ServerStatus
from wxai.services.mcp_client import get_mcp_client_pool
from wxai.services.mcp_tool_registry import MCPToolRegistry
from wxai.core.config import settings

logger = structlog.get_logger(__name__)


class MCPServerManager:
    """MCP Server 管理服务"""

    def __init__(self, db: AsyncSession):
        self.db = db
        self.registry = MCPToolRegistry(db)

    async def create_server(
        self,
        name: str,
        transport_type: TransportType,
        command: Optional[str] = None,
        url: Optional[str] = None,
        env_vars: Optional[Dict[str, str]] = None,
        auth_type: Optional[TransportType] = None,
        auth_config: Optional[Dict[str, Any]] = None,
        description: Optional[str] = None
    ) -> MCPServerConfig:
        """
        创建 MCP Server 配置

        Args:
            name: Server 名称
            transport_type: 传输类型
            command: StdIO 命令
            url: HTTP/SSE URL
            env_vars: 环境变量
            auth_type: 认证类型
            auth_config: 认证配置
            description: 描述

        Returns:
            创建的 Server 配置
        """
        from wxai.models.mcp import AuthType
        
        if auth_type is None:
            auth_type = AuthType.NONE
            
        server = MCPServerConfig(
            name=name,
            description=description,
            transport_type=transport_type,
            command=command,
            url=url,
            env_vars=env_vars,
            auth_type=auth_type,
            auth_config=auth_config,
            status=ServerStatus.INACTIVE,
            is_enabled=True
        )

        self.db.add(server)
        await self.db.commit()
        await self.db.refresh(server)

        logger.info("MCP Server created", server_id=server.id, name=name)
        return server

    async def get_server(self, server_id: int) -> Optional[MCPServerConfig]:
        """
        获取 Server 配置

        Args:
            server_id: Server ID

        Returns:
            Server 配置
        """
        result = await self.db.execute(
            select(MCPServerConfig).where(MCPServerConfig.id == server_id)
        )
        return result.scalar_one_or_none()

    async def list_servers(
        self,
        enabled_only: bool = False,
        active_only: bool = False
    ) -> List[MCPServerConfig]:
        """
        列出 Server 配置

        Args:
            enabled_only: 是否只返回启用的
            active_only: 是否只返回活跃的

        Returns:
            Server 配置列表
        """
        query = select(MCPServerConfig)

        if enabled_only:
            query = query.where(MCPServerConfig.is_enabled == True)

        if active_only:
            query = query.where(MCPServerConfig.status == ServerStatus.ACTIVE)

        query = query.order_by(MCPServerConfig.created_at.desc())

        result = await self.db.execute(query)
        return result.scalars().all()

    async def update_server(
        self,
        server_id: int,
        name: Optional[str] = None,
        description: Optional[str] = None,
        command: Optional[str] = None,
        url: Optional[str] = None,
        env_vars: Optional[Dict[str, str]] = None,
        auth_type: Optional[TransportType] = None,
        auth_config: Optional[Dict[str, Any]] = None,
        is_enabled: Optional[bool] = None,
        transport_type: Optional[TransportType] = None
    ) -> Optional[MCPServerConfig]:
        """
        更新 Server 配置

        Args:
            server_id: Server ID
            name: 名称
            description: 描述
            command: 命令
            url: URL
            env_vars: 环境变量
            auth_type: 认证类型
            auth_config: 认证配置
            is_enabled: 是否启用
            transport_type: 传输类型

        Returns:
            更新后的 Server 配置
        """
        server = await self.get_server(server_id)
        if not server:
            return None

        if name is not None:
            server.name = name
        if description is not None:
            server.description = description
        if command is not None:
            server.command = command
        if url is not None:
            server.url = url
        if env_vars is not None:
            server.env_vars = env_vars
        if auth_type is not None:
            server.auth_type = auth_type
        if auth_config is not None:
            server.auth_config = auth_config
        if is_enabled is not None:
            server.is_enabled = is_enabled
        if transport_type is not None:
            server.transport_type = transport_type

        server.updated_at = datetime.now(timezone.utc)

        await self.db.commit()
        await self.db.refresh(server)

        logger.info("MCP Server updated", server_id=server_id)
        return server

    async def delete_server(self, server_id: int) -> bool:
        """
        删除 Server 配置

        Args:
            server_id: Server ID

        Returns:
            是否删除成功
        """
        server = await self.get_server(server_id)
        if not server:
            return False

        # 断开连接
        pool = get_mcp_client_pool()
        await pool.remove_client(server_id)

        # 删除配置
        await self.db.delete(server)
        await self.db.commit()

        logger.info("MCP Server deleted", server_id=server_id)
        return True

    async def enable_server(self, server_id: int) -> bool:
        """
        启用 Server

        Args:
            server_id: Server ID

        Returns:
            是否启用成功
        """
        server = await self.get_server(server_id)
        if not server:
            return False

        server.is_enabled = True
        server.updated_at = datetime.now(timezone.utc)
        await self.db.commit()

        logger.info("MCP Server enabled", server_id=server_id)
        return True

    async def disable_server(self, server_id: int) -> bool:
        """
        禁用 Server

        Args:
            server_id: Server ID

        Returns:
            是否禁用成功
        """
        server = await self.get_server(server_id)
        if not server:
            return False

        server.is_enabled = False
        server.status = ServerStatus.INACTIVE
        server.updated_at = datetime.now(timezone.utc)
        await self.db.commit()

        # 断开连接
        pool = get_mcp_client_pool()
        await pool.remove_client(server_id)

        logger.info("MCP Server disabled", server_id=server_id)
        return True

    async def connect_server(self, server_id: int) -> bool:
        """
        连接 Server

        Args:
            server_id: Server ID

        Returns:
            是否连接成功
        """
        server = await self.get_server(server_id)
        if not server:
            return False

        if not server.is_enabled:
            logger.warning("Server is disabled", server_id=server_id)
            return False

        try:
            # 更新状态为连接中
            server.status = ServerStatus.CONNECTING
            await self.db.commit()

            # 发现工具
            tools = await self.registry.discover_tools(server_id)

            if tools:
                server.status = ServerStatus.ACTIVE
                server.last_error = None
                await self.db.commit()
                logger.info("Server connected successfully", server_id=server_id)
                return True
            else:
                server.status = ServerStatus.ERROR
                server.last_error = "No tools discovered"
                await self.db.commit()
                logger.error("Server connection failed: no tools", server_id=server_id)
                return False

        except Exception as e:
            server.status = ServerStatus.ERROR
            server.last_error = str(e)
            await self.db.commit()
            logger.error("Server connection failed", server_id=server_id, error=str(e))
            return False

    async def disconnect_server(self, server_id: int) -> bool:
        """
        断开 Server 连接

        Args:
            server_id: Server ID

        Returns:
            是否断开成功
        """
        server = await self.get_server(server_id)
        if not server:
            return False

        # 断开连接
        pool = get_mcp_client_pool()
        await pool.remove_client(server_id)

        # 更新状态
        server.status = ServerStatus.INACTIVE
        server.updated_at = datetime.now(timezone.utc)
        await self.db.commit()

        logger.info("Server disconnected", server_id=server_id)
        return True

    async def get_server_status(self, server_id: int) -> Optional[Dict[str, Any]]:
        """
        获取 Server 状态

        Args:
            server_id: Server ID

        Returns:
            状态信息
        """
        server = await self.get_server(server_id)
        if not server:
            return None

        # 获取工具统计
        result = await self.db.execute(
            select(MCPToolRegistration).where(
                MCPToolRegistration.server_id == server_id
            )
        )
        tools = result.scalars().all()

        total_calls = sum(t.call_count for t in tools)
        total_success = sum(t.success_count for t in tools)
        total_errors = sum(t.error_count for t in tools)

        return {
            "id": server.id,
            "name": server.name,
            "status": server.status.value,
            "is_enabled": server.is_enabled,
            "total_tools": server.total_tools,
            "active_tools": sum(1 for t in tools if t.is_active),
            "total_calls": total_calls,
            "total_success": total_success,
            "total_errors": total_errors,
            "last_health_check": server.last_health_check.isoformat() if server.last_health_check else None,
            "last_error": server.last_error,
            "updated_at": server.updated_at.isoformat() if server.updated_at else None
        }

    async def reconnect_server(self, server_id: int) -> bool:
        """
        重新连接 Server（自动重连）

        Args:
            server_id: Server ID

        Returns:
            是否重连成功
        """
        logger.info("Attempting to reconnect server", server_id=server_id)

        # 先断开
        await self.disconnect_server(server_id)

        # 等待一小段时间
        import asyncio
        await asyncio.sleep(1)

        # 再连接
        return await self.connect_server(server_id)

    async def get_server_tools(self, server_id: int) -> List[MCPToolRegistration]:
        """
        获取 Server 的工具列表

        Args:
            server_id: Server ID

        Returns:
            工具列表
        """
        return await self.registry.get_tools(server_id, active_only=True)
