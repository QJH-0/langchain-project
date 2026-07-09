"""AI 处理模型

包含 Prompt 模板和 AI 模型配置。
"""

from datetime import datetime
from typing import Optional

from sqlalchemy import (
    String, Text, Integer, Boolean, DateTime, JSON, Float,
    ForeignKey, Index,
)
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql import func

from wxai.db.session import Base


class PromptTemplate(Base):
    """Prompt 模板表"""

    __tablename__ = "prompt_templates"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False, index=True, comment="模板名称")
    description: Mapped[Optional[str]] = mapped_column(String(500), comment="模板描述")

    # Prompt 内容
    system_prompt: Mapped[Optional[str]] = mapped_column(Text, comment="系统提示")
    user_prompt: Mapped[str] = mapped_column(Text, nullable=False, comment="用户提示模板 (Jinja2)")
    few_shot_examples: Mapped[Optional[list]] = mapped_column(JSON, comment="少样本示例")

    # 变量校验
    variables_schema: Mapped[Optional[dict]] = mapped_column(JSON, comment="变量 JSON Schema")

    # 版本管理
    version: Mapped[int] = mapped_column(Integer, default=1, comment="版本号")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, comment="是否激活")
    category: Mapped[str] = mapped_column(String(50), default="general", index=True, comment="分类")

    # 创建者
    created_by: Mapped[Optional[int]] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), comment="创建者"
    )

    # 时间戳
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now(), comment="创建时间")
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=func.now(), onupdate=func.now(), comment="更新时间"
    )

    __table_args__ = (
        Index("idx_prompt_template_category", "category"),
        Index("idx_prompt_template_active", "is_active"),
        {"comment": "Prompt 模板表"},
    )


class AIModelConfig(Base):
    """AI 模型配置表"""

    __tablename__ = "ai_model_configs"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False, comment="模型配置名称")

    # 提供商和模型
    provider: Mapped[str] = mapped_column(
        String(50), nullable=False, comment="提供商: openai/anthropic/ollama"
    )
    model_name: Mapped[str] = mapped_column(String(100), nullable=False, comment="模型名称")

    # 认证
    api_key: Mapped[Optional[str]] = mapped_column(String(500), comment="API Key")
    base_url: Mapped[Optional[str]] = mapped_column(String(500), comment="API Base URL")

    # 路由配置
    is_default: Mapped[bool] = mapped_column(Boolean, default=False, comment="是否默认模型")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, comment="是否启用")
    priority: Mapped[int] = mapped_column(Integer, default=0, comment="路由优先级 (数字越大优先级越高)")

    # 模型参数
    max_tokens: Mapped[int] = mapped_column(Integer, default=4096, comment="最大 Token")
    temperature: Mapped[float] = mapped_column(Float, default=0.7, comment="温度参数")

    # 额外配置
    config: Mapped[Optional[dict]] = mapped_column(JSON, comment="额外配置")

    # 时间戳
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now(), comment="创建时间")
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=func.now(), onupdate=func.now(), comment="更新时间"
    )

    __table_args__ = (
        Index("idx_ai_model_config_provider", "provider"),
        Index("idx_ai_model_config_active", "is_active"),
        Index("idx_ai_model_config_default", "is_default"),
        {"comment": "AI 模型配置表"},
    )
