"""Prompt 模板模型"""

from datetime import datetime
from typing import Optional
from sqlalchemy import String, Text, Integer, JSON, DateTime, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from src.wxai.db.base import Base


class PromptTemplate(Base):
    """Prompt 模板表"""

    __tablename__ = "prompt_templates"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False, index=True, comment="模板名称")
    category: Mapped[str] = mapped_column(String(50), nullable=False, index=True, comment="模板分类")
    version: Mapped[int] = mapped_column(Integer, default=1, nullable=False, comment="版本号")
    is_active: Mapped[bool] = mapped_column(default=True, nullable=False, comment="是否激活")
    
    # 模板内容
    system_prompt: Mapped[str] = mapped_column(Text, nullable=True, comment="系统提示词")
    user_prompt: Mapped[str] = mapped_column(Text, nullable=False, comment="用户提示词模板")
    few_shot_examples: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True, comment="少样本示例")
    
    # 变量定义
    variables_schema: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True, comment="变量 Schema 定义")
    
    # 元数据
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True, comment="模板描述")
    tags: Mapped[Optional[list[str]]] = mapped_column(JSON, nullable=True, comment="标签列表")
    
    # 审计字段
    created_by: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id"), nullable=True, comment="创建人")
    updated_by: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id"), nullable=True, comment="更新人")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), comment="创建时间")
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), comment="更新时间"
    )

    # 关系
    creator = relationship("User", foreign_keys=[created_by], backref="created_prompts")
    updater = relationship("User", foreign_keys=[updated_by], backref="updated_prompts")

    def __repr__(self) -> str:
        return f"<PromptTemplate(name={self.name}, version={self.version}, category={self.category})>"
