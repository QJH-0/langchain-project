"""AI 任务记录模型"""

from datetime import datetime
from typing import Optional
from sqlalchemy import String, Text, Integer, Float, JSON, DateTime, ForeignKey, Enum as SQLEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func
import enum

from src.wxai.db.base import Base


class TaskStatus(str, enum.Enum):
    """任务状态"""
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class AITask(Base):
    """AI 任务记录表"""

    __tablename__ = "ai_tasks"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    task_type: Mapped[str] = mapped_column(String(50), nullable=False, index=True, comment="任务类型")
    status: Mapped[TaskStatus] = mapped_column(SQLEnum(TaskStatus), default=TaskStatus.PENDING, nullable=False, index=True, comment="任务状态")
    
    # 输入
    input_data: Mapped[dict] = mapped_column(JSON, nullable=False, comment="输入数据")
    prompt_template_id: Mapped[Optional[int]] = mapped_column(ForeignKey("prompt_templates.id"), nullable=True, comment="使用的 Prompt 模板 ID")
    model_config_id: Mapped[Optional[int]] = mapped_column(ForeignKey("ai_model_configs.id"), nullable=True, comment="使用的模型配置 ID")
    
    # 输出
    output_data: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True, comment="输出数据")
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True, comment="错误信息")
    
    # 统计
    input_tokens: Mapped[Optional[int]] = mapped_column(Integer, nullable=True, comment="输入 Token 数")
    output_tokens: Mapped[Optional[int]] = mapped_column(Integer, nullable=True, comment="输出 Token 数")
    total_tokens: Mapped[Optional[int]] = mapped_column(Integer, nullable=True, comment="总 Token 数")
    latency_ms: Mapped[Optional[float]] = mapped_column(Float, nullable=True, comment="延迟（毫秒）")
    
    # 审核结果
    moderation_result: Mapped[Optional[str]] = mapped_column(String(20), nullable=True, comment="审核结果")
    moderation_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True, comment="审核分数")
    moderation_details: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True, comment="审核详情")
    
    # 关联
    user_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id"), nullable=True, comment="用户 ID")
    news_article_id: Mapped[Optional[int]] = mapped_column(ForeignKey("news_articles.id"), nullable=True, comment="关联的新闻文章 ID")
    
    # 审计字段
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), comment="创建时间")
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), comment="更新时间"
    )
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True, comment="完成时间")

    # 关系
    user = relationship("User", backref="ai_tasks")
    prompt_template = relationship("PromptTemplate", backref="ai_tasks")
    model_config = relationship("AIModelConfig", backref="ai_tasks")
    news_article = relationship("NewsArticle", backref="ai_tasks")

    def __repr__(self) -> str:
        return f"<AITask(id={self.id}, task_type={self.task_type}, status={self.status})>"
