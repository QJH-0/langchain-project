"""MCP 集成 API 路由"""

from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
import structlog

from wxai.db.session import async_session
from wxai.schemas.mcp import (
    MCPServerConfigCreate,
    MCPServerConfigUpdate,
    MCPServerConfigResponse,
    MCPServerStatusResponse,
    MCPToolRegistrationResponse,
    MCPToolCallRequest,
    MCPToolCallResponse,
    MCPToolCallLogResponse,
    MCPServerListResponse,
    MCPToolListResponse,
    MCPToolCallLogListResponse,
)
from wxai.services.mcp_server_manager import MCPServerManager
from wxai.services.mcp_tool_executor import MCPToolExecutor
from wxai.services.mcp_tool_registry import MCPToolRegistry
from wxai.models.mcp import MCPServerConfig, MCPToolCallLog
from wxai.models.mcp import TransportType
from sqlalchemy import select, and_, desc

logger = structlog.get_logger(__name__)

router = APIRouter(prefix="/mcp", tags=["MCP"])


@router.post("/servers", response_model=MCPServerConfigResponse)
async def create_server(server_data: MCPServerConfigCreate):
    """创建 MCP Server 配置"""
    async with async_session() as db:
        manager = MCPServerManager(db)
        server = await manager.create_server(
            name=server_data.name,
            transport_type=server_data.transport_type,
            command=server_data.command,
            url=server_data.url,
            env_vars=server_data.env_vars,
            auth_type=server_data.auth_type,
            auth_config=server_data.auth_config,
            description=server_data.description
        )
        return server


@router.get("/servers", response_model=MCPServerListResponse)
async def list_servers(
    enabled_only: bool = Query(False, description="是否只返回启用的"),
    active_only: bool = Query(False, description="是否只返回活跃的")
):
    """列出 MCP Server 配置"""
    async with async_session() as db:
        manager = MCPServerManager(db)
        servers = await manager.list_servers(
            enabled_only=enabled_only,
            active_only=active_only
        )
        return MCPServerListResponse(servers=servers, total=len(servers))


@router.get("/servers/{server_id}", response_model=MCPServerConfigResponse)
async def get_server(server_id: int):
    """获取 MCP Server 配置"""
    async with async_session() as db:
        manager = MCPServerManager(db)
        server = await manager.get_server(server_id)
        if not server:
            raise HTTPException(status_code=404, detail="Server not found")
        return server


@router.put("/servers/{server_id}", response_model=MCPServerConfigResponse)
async def update_server(server_id: int, server_data: MCPServerConfigUpdate):
    """更新 MCP Server 配置"""
    async with async_session() as db:
        manager = MCPServerManager(db)
        server = await manager.update_server(
            server_id=server_id,
            name=server_data.name,
            description=server_data.description,
            transport_type=server_data.transport_type,
            command=server_data.command,
            url=server_data.url,
            env_vars=server_data.env_vars,
            auth_type=server_data.auth_type,
            auth_config=server_data.auth_config,
            is_enabled=server_data.is_enabled
        )
        if not server:
            raise HTTPException(status_code=404, detail="Server not found")
        return server


@router.delete("/servers/{server_id}")
async def delete_server(server_id: int):
    """删除 MCP Server 配置"""
    async with async_session() as db:
        manager = MCPServerManager(db)
        success = await manager.delete_server(server_id)
        if not success:
            raise HTTPException(status_code=404, detail="Server not found")
        return {"message": "Server deleted successfully"}


@router.post("/servers/{server_id}/enable")
async def enable_server(server_id: int):
    """启用 MCP Server"""
    async with async_session() as db:
        manager = MCPServerManager(db)
        success = await manager.enable_server(server_id)
        if not success:
            raise HTTPException(status_code=404, detail="Server not found")
        return {"message": "Server enabled successfully"}


@router.post("/servers/{server_id}/disable")
async def disable_server(server_id: int):
    """禁用 MCP Server"""
    async with async_session() as db:
        manager = MCPServerManager(db)
        success = await manager.disable_server(server_id)
        if not success:
            raise HTTPException(status_code=404, detail="Server not found")
        return {"message": "Server disabled successfully"}


@router.post("/servers/{server_id}/connect")
async def connect_server(server_id: int):
    """连接 MCP Server"""
    async with async_session() as db:
        manager = MCPServerManager(db)
        success = await manager.connect_server(server_id)
        if not success:
            raise HTTPException(status_code=400, detail="Failed to connect to server")
        return {"message": "Server connected successfully"}


@router.post("/servers/{server_id}/disconnect")
async def disconnect_server(server_id: int):
    """断开 MCP Server 连接"""
    async with async_session() as db:
        manager = MCPServerManager(db)
        success = await manager.disconnect_server(server_id)
        if not success:
            raise HTTPException(status_code=404, detail="Server not found")
        return {"message": "Server disconnected successfully"}


@router.post("/servers/{server_id}/reconnect")
async def reconnect_server(server_id: int):
    """重新连接 MCP Server"""
    async with async_session() as db:
        manager = MCPServerManager(db)
        success = await manager.reconnect_server(server_id)
        if not success:
            raise HTTPException(status_code=400, detail="Failed to reconnect to server")
        return {"message": "Server reconnected successfully"}


@router.get("/servers/{server_id}/status", response_model=MCPServerStatusResponse)
async def get_server_status(server_id: int):
    """获取 MCP Server 状态"""
    async with async_session() as db:
        manager = MCPServerManager(db)
        status = await manager.get_server_status(server_id)
        if not status:
            raise HTTPException(status_code=404, detail="Server not found")
        return MCPServerStatusResponse(**status)


@router.get("/servers/{server_id}/tools", response_model=MCPToolListResponse)
async def list_server_tools(server_id: int, active_only: bool = Query(True, description="是否只返回活跃工具")):
    """列出 MCP Server 的工具"""
    async with async_session() as db:
        manager = MCPServerManager(db)
        tools = await manager.get_server_tools(server_id)
        if active_only:
            tools = [t for t in tools if t.is_active]
        return MCPToolListResponse(tools=tools, total=len(tools))


@router.post("/tools/call", response_model=MCPToolCallResponse)
async def call_tool(call_request: MCPToolCallRequest):
    """调用 MCP 工具"""
    async with async_session() as db:
        executor = MCPToolExecutor(db)
        result = await executor.call_tool(
            server_id=call_request.server_id,
            tool_name=call_request.tool_name,
            arguments=call_request.arguments,
            timeout=call_request.timeout
        )
        return MCPToolCallResponse(**result)


@router.get("/servers/{server_id}/tools/{tool_name}", response_model=MCPToolRegistrationResponse)
async def get_server_tool(server_id: int, tool_name: str):
    """获取 MCP Server 的特定工具"""
    async with async_session() as db:
        registry = MCPToolRegistry(db)
        tool = await registry.get_tool_by_name(server_id, tool_name)
        if not tool:
            raise HTTPException(status_code=404, detail="Tool not found")
        return tool


@router.get("/servers/{server_id}/tools/discover")
async def discover_server_tools(server_id: int):
    """发现 MCP Server 的工具"""
    async with async_session() as db:
        registry = MCPToolRegistry(db)
        tools = await registry.discover_tools(server_id)
        return {
            "server_id": server_id,
            "tools": tools,
            "total": len(tools)
        }


@router.get("/logs", response_model=MCPToolCallLogListResponse)
async def list_call_logs(
    server_id: Optional[int] = Query(None, description="Server ID"),
    tool_name: Optional[str] = Query(None, description="工具名称"),
    status: Optional[str] = Query(None, description="状态"),
    limit: int = Query(50, ge=1, le=100, description="返回数量"),
    offset: int = Query(0, ge=0, description="偏移量")
):
    """列出工具调用日志"""
    async with async_session() as db:
        query = select(MCPToolCallLog)

        conditions = []
        if server_id:
            conditions.append(MCPToolCallLog.server_id == server_id)
        if tool_name:
            conditions.append(MCPToolCallLog.tool_name == tool_name)
        if status:
            conditions.append(MCPToolCallLog.status == status)

        if conditions:
            query = query.where(and_(*conditions))

        query = query.order_by(desc(MCPToolCallLog.created_at))
        query = query.offset(offset).limit(limit)

        result = await db.execute(query)
        logs = result.scalars().all()

        # 获取总数
        from sqlalchemy import func as sa_func
        count_query = select(sa_func.count()).select_from(MCPToolCallLog)
        if conditions:
            count_query = count_query.where(and_(*conditions))
        total_result = await db.execute(count_query)
        total = total_result.scalar()

        return MCPToolCallLogListResponse(logs=logs, total=total)


@router.get("/logs/{log_id}", response_model=MCPToolCallLogResponse)
async def get_call_log(log_id: int):
    """获取工具调用日志"""
    async with async_session() as db:
        result = await db.execute(
            select(MCPToolCallLog).where(MCPToolCallLog.id == log_id)
        )
        log = result.scalar_one_or_none()
        if not log:
            raise HTTPException(status_code=404, detail="Log not found")
        return log
