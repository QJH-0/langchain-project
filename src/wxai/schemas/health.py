"""健康检查相关 Schema"""

from typing import Any
from pydantic import BaseModel, Field


class HealthStatus(BaseModel):
    """健康状态"""
    status: str = Field(..., description="服务状态: ok, error")
    version: str = Field(..., description="应用版本")


class DependencyStatus(BaseModel):
    """依赖服务状态"""
    name: str = Field(..., description="服务名称")
    status: str = Field(..., description="状态: healthy, unhealthy")
    latency_ms: float = Field(..., description="延迟（毫秒）")
    details: dict[str, Any] | None = Field(default=None, description="详细信息")


class ReadyStatus(BaseModel):
    """就绪状态"""
    status: str = Field(..., description="就绪状态: ready, not_ready")
    dependencies: list[DependencyStatus] = Field(default_factory=list, description="依赖服务状态")
