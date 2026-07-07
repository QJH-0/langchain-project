"""MCP 相关数据模式"""

from typing import Optional, Dict, Any, List
from pydantic import BaseModel, Field
from datetime import datetime
from wxai.models.mcp import TransportType, ServerStatus, AuthType


class MCPServerConfigCreate(BaseModel):
    """创建 MCP Server 配置请求"""
    name: str = Field(..., description="Server 名称")
    description: Optional[str] = Field(None, description="Server 描述")
    transport_type: TransportType = Field(..., description="传输类型")
    command: Optional[str] = Field(None, description="StdIO 命令")
    url: Optional[str] = Field(None, description="HTTP/SSE URL")
    env_vars: Optional[Dict[str, str]] = Field(None, description="环境变量")
    auth_type: AuthType = Field(default=AuthType.NONE, description="认证类型")
    auth_config: Optional[Dict[str, Any]] = Field(None, description="认证配置")


class MCPServerConfigUpdate(BaseModel):
    """更新 MCP Server 配置请求"""
    name: Optional[str] = Field(None, description="Server 名称")
    description: Optional[str] = Field(None, description="Server 描述")
    transport_type: Optional[TransportType] = Field(None, description="传输类型")
    command: Optional[str] = Field(None, description="StdIO 命令")
    url: Optional[str] = Field(None, description="HTTP/SSE URL")
    env_vars: Optional[Dict[str, str]] = Field(None, description="环境变量")
    auth_type: Optional[AuthType] = Field(None, description="认证类型")
    auth_config: Optional[Dict[str, Any]] = Field(None, description="认证配置")
    is_enabled: Optional[bool] = Field(None, description="是否启用")


class MCPServerConfigResponse(BaseModel):
    """MCP Server 配置响应"""
    id: int
    name: str
    description: Optional[str]
    transport_type: TransportType
    command: Optional[str]
    url: Optional[str]
    env_vars: Optional[Dict[str, str]]
    status: ServerStatus
    is_enabled: bool
    total_tools: int
    last_health_check: Optional[datetime]
    last_error: Optional[str]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class MCPServerStatusResponse(BaseModel):
    """MCP Server 状态响应"""
    id: int
    name: str
    status: str
    is_enabled: bool
    total_tools: int
    active_tools: int
    total_calls: int
    total_success: int
    total_errors: int
    last_health_check: Optional[str]
    last_error: Optional[str]
    updated_at: Optional[str]


class MCPToolRegistrationResponse(BaseModel):
    """MCP 工具注册响应"""
    id: int
    server_id: int
    tool_name: str
    tool_description: Optional[str]
    tool_schema: Dict[str, Any]
    is_cached: bool
    cache_expires_at: Optional[datetime]
    is_active: bool
    call_count: int
    success_count: int
    error_count: int
    avg_latency_ms: Optional[int]
    discovered_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class MCPToolCallRequest(BaseModel):
    """MCP 工具调用请求"""
    server_id: int = Field(..., description="Server ID")
    tool_name: str = Field(..., description="工具名称")
    arguments: Dict[str, Any] = Field(..., description="工具参数")
    timeout: Optional[int] = Field(None, description="超时时间（秒）")


class MCPToolCallResponse(BaseModel):
    """MCP 工具调用响应"""
    success: bool
    result: Optional[Dict[str, Any]]
    error: Optional[str]
    trace_id: str
    latency_ms: Optional[int]


class MCPToolCallLogResponse(BaseModel):
    """MCP 工具调用日志响应"""
    id: int
    server_id: int
    tool_id: Optional[int]
    tool_name: str
    parameters: Optional[Dict[str, Any]]
    result: Optional[Dict[str, Any]]
    error_message: Optional[str]
    status: str
    latency_ms: int
    trace_id: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True


class MCPServerListResponse(BaseModel):
    """MCP Server 列表响应"""
    servers: List[MCPServerConfigResponse]
    total: int


class MCPToolListResponse(BaseModel):
    """MCP 工具列表响应"""
    tools: List[MCPToolRegistrationResponse]
    total: int


class MCPToolCallLogListResponse(BaseModel):
    """MCP 工具调用日志列表响应"""
    logs: List[MCPToolCallLogResponse]
    total: int
