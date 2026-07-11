"""MCP 集成相关模型"""

from datetime import datetime
from typing import Optional
from sqlalchemy import String, Text, Integer, Boolean, DateTime, JSON, ForeignKey, Enum as SQLEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func
import enum

from wxai.db.session import Base


class TransportType(str, enum.Enum):
    """传输类型"""
    STDIO = "stdio"
    HTTP = "http"
    SSE = "sse"


class AuthType(str, enum.Enum):
    """认证类型"""
    NONE = "none"
    BEARER_TOKEN = "bearer_token"
    API_KEY = "api_key"
    BASIC_AUTH = "basic_auth"


class ServerStatus(str, enum.Enum):
    """Server 状态"""
    ACTIVE = "active"
    INACTIVE = "inactive"
    ERROR = "error"
    CONNECTING = "connecting"


class MCPServerConfig(Base):
    """MCP Server 配置表"""

    __tablename__ = "mcp_server_configs"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False, comment="Server 名称")
    description: Mapped[Optional[str]] = mapped_column(Text, comment="Server 描述")
    
    # 连接配置
    transport_type: Mapped[str] = mapped_column(
        SQLEnum(TransportType, values_callable=lambda x: [e.value for e in x]),
        nullable=False, comment="传输类型"
    )
    command: Mapped[Optional[str]] = mapped_column(Text, comment="StdIO 命令")
    url: Mapped[Optional[str]] = mapped_column(String(500), comment="HTTP/SSE URL")
    env_vars: Mapped[Optional[dict]] = mapped_column(JSON, comment="环境变量")
    
    # 认证配置
    auth_type: Mapped[str] = mapped_column(
        SQLEnum(AuthType, values_callable=lambda x: [e.value for e in x]),
        default=AuthType.NONE, comment="认证类型"
    )
    auth_config: Mapped[Optional[dict]] = mapped_column(JSON, comment="认证配置（token、api_key、username/password等）")
    
    # 状态
    status: Mapped[str] = mapped_column(
        SQLEnum(ServerStatus, values_callable=lambda x: [e.value for e in x]),
        default=ServerStatus.INACTIVE, comment="Server 状态"
    )
    is_enabled: Mapped[bool] = mapped_column(Boolean, default=True, comment="是否启用")
    
    # 统计
    total_tools: Mapped[int] = mapped_column(Integer, default=0, comment="工具总数")
    last_health_check: Mapped[Optional[datetime]] = mapped_column(DateTime, comment="最后健康检查时间")
    last_error: Mapped[Optional[str]] = mapped_column(Text, comment="最后错误信息")
    
    # 时间戳
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now(), comment="创建时间")
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=func.now(), onupdate=func.now(), comment="更新时间"
    )

    # 关系
    tools: Mapped[list["MCPToolRegistration"]] = relationship(
        "MCPToolRegistration", back_populates="server", cascade="all, delete-orphan"
    )
    call_logs: Mapped[list["MCPToolCallLog"]] = relationship(
        "MCPToolCallLog", back_populates="server", cascade="all, delete-orphan"
    )

    __table_args__ = (
        {"comment": "MCP Server 配置表"},
    )


class MCPToolRegistration(Base):
    """MCP 工具注册表"""

    __tablename__ = "mcp_tool_registrations"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    server_id: Mapped[int] = mapped_column(
        ForeignKey("mcp_server_configs.id", ondelete="CASCADE"), nullable=False, comment="Server ID"
    )
    
    # 工具信息
    tool_name: Mapped[str] = mapped_column(String(200), nullable=False, comment="工具名称")
    tool_description: Mapped[Optional[str]] = mapped_column(Text, comment="工具描述")
    tool_schema: Mapped[dict] = mapped_column(JSON, nullable=False, comment="工具 Schema")
    
    # 缓存状态
    is_cached: Mapped[bool] = mapped_column(Boolean, default=True, comment="是否已缓存")
    cache_expires_at: Mapped[Optional[datetime]] = mapped_column(DateTime, comment="缓存过期时间")
    
    # 状态
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, comment="是否活跃")
    
    # 统计
    call_count: Mapped[int] = mapped_column(Integer, default=0, comment="调用次数")
    success_count: Mapped[int] = mapped_column(Integer, default=0, comment="成功次数")
    error_count: Mapped[int] = mapped_column(Integer, default=0, comment="错误次数")
    avg_latency_ms: Mapped[Optional[float]] = mapped_column(Integer, comment="平均延迟（毫秒）")
    
    # 时间戳
    discovered_at: Mapped[datetime] = mapped_column(DateTime, default=func.now(), comment="发现时间")
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=func.now(), onupdate=func.now(), comment="更新时间"
    )

    # 关系
    server: Mapped["MCPServerConfig"] = relationship("MCPServerConfig", back_populates="tools")
    call_logs: Mapped[list["MCPToolCallLog"]] = relationship(
        "MCPToolCallLog", back_populates="tool", cascade="all, delete-orphan"
    )

    __table_args__ = (
        {"comment": "MCP 工具注册表"},
    )


class MCPToolCallLog(Base):
    """MCP 工具调用日志表"""

    __tablename__ = "mcp_tool_call_logs"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    server_id: Mapped[int] = mapped_column(
        ForeignKey("mcp_server_configs.id", ondelete="CASCADE"), nullable=False, comment="Server ID"
    )
    tool_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("mcp_tool_registrations.id", ondelete="SET NULL"), comment="工具 ID"
    )
    
    # 调用信息
    tool_name: Mapped[str] = mapped_column(String(200), nullable=False, comment="工具名称")
    parameters: Mapped[Optional[dict]] = mapped_column(JSON, comment="调用参数")
    
    # 结果
    result: Mapped[Optional[dict]] = mapped_column(JSON, comment="调用结果")
    error_message: Mapped[Optional[str]] = mapped_column(Text, comment="错误信息")
    
    # 性能
    status: Mapped[str] = mapped_column(String(20), nullable=False, comment="状态：success/error/timeout")
    latency_ms: Mapped[int] = mapped_column(Integer, comment="延迟（毫秒）")
    
    # 追踪
    trace_id: Mapped[Optional[str]] = mapped_column(String(100), comment="追踪 ID")
    
    # 时间戳
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now(), comment="创建时间")

    # 关系
    server: Mapped["MCPServerConfig"] = relationship("MCPServerConfig", back_populates="call_logs")
    tool: Mapped["MCPToolRegistration"] = relationship("MCPToolRegistration", back_populates="call_logs")

    __table_args__ = (
        {"comment": "MCP 工具调用日志表"},
    )
