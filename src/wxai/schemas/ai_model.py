"""AI 模型配置 Schema"""

from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field, field_validator


class AIModelConfigCreate(BaseModel):
    """创建 AI 模型配置请求"""
    name: str = Field(..., min_length=1, max_length=100, description="模型名称")
    provider: str = Field(..., min_length=1, max_length=50, description="提供商")
    model_id: str = Field(..., min_length=1, max_length=200, description="模型 ID")
    base_url: Optional[str] = Field(None, max_length=500, description="API Base URL")
    api_key: Optional[str] = Field(None, max_length=500, description="API Key")
    temperature: float = Field(default=0.7, ge=0.0, le=2.0, description="温度")
    max_tokens: Optional[int] = Field(None, gt=0, description="最大 Token 数")
    top_p: Optional[float] = Field(None, ge=0.0, le=1.0, description="Top P")
    priority: int = Field(default=0, description="优先级")
    is_primary: bool = Field(default=False, description="是否为主模型")
    is_backup: bool = Field(default=False, description="是否为备用模型")
    rpm_limit: Optional[int] = Field(None, gt=0, description="每分钟请求限制")
    tpm_limit: Optional[int] = Field(None, gt=0, description="每分钟 Token 限制")
    daily_limit: Optional[int] = Field(None, gt=0, description="每日请求限制")
    description: Optional[str] = Field(None, max_length=500, description="描述")
    capabilities: Optional[List[str]] = Field(None, description="能力列表")


class AIModelConfigUpdate(BaseModel):
    """更新 AI 模型配置请求"""
    base_url: Optional[str] = Field(None, max_length=500, description="API Base URL")
    api_key: Optional[str] = Field(None, max_length=500, description="API Key")
    temperature: Optional[float] = Field(None, ge=0.0, le=2.0, description="温度")
    max_tokens: Optional[int] = Field(None, gt=0, description="最大 Token 数")
    top_p: Optional[float] = Field(None, ge=0.0, le=1.0, description="Top P")
    priority: Optional[int] = Field(None, description="优先级")
    is_primary: Optional[bool] = Field(None, description="是否为主模型")
    is_backup: Optional[bool] = Field(None, description="是否为备用模型")
    rpm_limit: Optional[int] = Field(None, gt=0, description="每分钟请求限制")
    tpm_limit: Optional[int] = Field(None, gt=0, description="每分钟 Token 限制")
    daily_limit: Optional[int] = Field(None, gt=0, description="每日请求限制")
    is_enabled: Optional[bool] = Field(None, description="是否启用")
    description: Optional[str] = Field(None, max_length=500, description="描述")
    capabilities: Optional[List[str]] = Field(None, description="能力列表")


class AIModelConfigResponse(BaseModel):
    """AI 模型配置响应"""
    id: int
    name: str
    provider: str
    model_id: str
    base_url: Optional[str]
    temperature: float
    max_tokens: Optional[int]
    top_p: Optional[float]
    priority: int
    is_primary: bool
    is_backup: bool
    rpm_limit: Optional[int]
    tpm_limit: Optional[int]
    daily_limit: Optional[int]
    is_enabled: bool
    is_healthy: bool
    last_health_check: Optional[datetime]
    failure_count: int
    circuit_breaker_open: bool
    circuit_breaker_opened_at: Optional[datetime]
    total_requests: int
    total_tokens: int
    total_failures: int
    avg_latency_ms: Optional[float]
    description: Optional[str]
    capabilities: Optional[List[str]]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class AIModelHealthCheck(BaseModel):
    """AI 模型健康检查响应"""
    model_id: int
    is_healthy: bool
    latency_ms: Optional[float]
    error: Optional[str]
