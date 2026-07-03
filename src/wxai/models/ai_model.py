"""AI 模型配置模型"""

from datetime import datetime
from typing import Optional
from sqlalchemy import String, Integer, Float, Boolean, JSON, DateTime, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from src.wxai.db.base import Base


class AIModelConfig(Base):
    """AI 模型配置表"""

    __tablename__ = "ai_model_configs"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False, index=True, comment="模型名称")
    provider: Mapped[str] = mapped_column(String(50), nullable=False, index=True, comment="提供商")
    model_id: Mapped[str] = mapped_column(String(200), nullable=False, comment="模型 ID")
    
    # 配置
    base_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True, comment="API Base URL")
    api_key: Mapped[Optional[str]] = mapped_column(String(500), nullable=True, comment="API Key")
    temperature: Mapped[float] = mapped_column(Float, default=0.7, nullable=False, comment="温度")
    max_tokens: Mapped[Optional[int]] = mapped_column(Integer, nullable=True, comment="最大 Token 数")
    top_p: Mapped[Optional[float]] = mapped_column(Float, nullable=True, comment="Top P")
    
    # 路由策略
    priority: Mapped[int] = mapped_column(Integer, default=0, nullable=False, comment="优先级（数字越大优先级越高）")
    is_primary: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, comment="是否为主模型")
    is_backup: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, comment="是否为备用模型")
    
    # 配额管理
    rpm_limit: Mapped[Optional[int]] = mapped_column(Integer, nullable=True, comment="每分钟请求限制")
    tpm_limit: Mapped[Optional[int]] = mapped_column(Integer, nullable=True, comment="每分钟 Token 限制")
    daily_limit: Mapped[Optional[int]] = mapped_column(Integer, nullable=True, comment="每日请求限制")
    
    # 健康状态
    is_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False, comment="是否启用")
    is_healthy: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False, comment="是否健康")
    last_health_check: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True, comment="最后健康检查时间")
    failure_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False, comment="失败计数")
    circuit_breaker_open: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, comment="熔断器是否打开")
    circuit_breaker_opened_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True, comment="熔断器打开时间")
    
    # 统计
    total_requests: Mapped[int] = mapped_column(Integer, default=0, nullable=False, comment="总请求数")
    total_tokens: Mapped[int] = mapped_column(Integer, default=0, nullable=False, comment="总 Token 数")
    total_failures: Mapped[int] = mapped_column(Integer, default=0, nullable=False, comment="总失败数")
    avg_latency_ms: Mapped[Optional[float]] = mapped_column(Float, nullable=True, comment="平均延迟（毫秒）")
    
    # 元数据
    description: Mapped[Optional[str]] = mapped_column(String(500), nullable=True, comment="描述")
    capabilities: Mapped[Optional[list[str]]] = mapped_column(JSON, nullable=True, comment="能力列表")
    
    # 审计字段
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), comment="创建时间")
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), comment="更新时间"
    )

    def __repr__(self) -> str:
        return f"<AIModelConfig(name={self.name}, provider={self.provider}, is_primary={self.is_primary})>"
