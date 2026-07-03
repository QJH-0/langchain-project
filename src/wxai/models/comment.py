"""评论模型"""

from datetime import datetime
from typing import TYPE_CHECKING
from uuid import uuid4

from sqlalchemy import Boolean, DateTime, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from wxai.db.session import Base

if TYPE_CHECKING:
    pass


class Comment(Base):
    """评论模型"""

    __tablename__ = "comments"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    content: Mapped[str] = mapped_column(Text, nullable=False)
    
    # 关联信息
    blog_id: Mapped[str] = mapped_column(String(36), nullable=False, index=True)
    author_id: Mapped[str] = mapped_column(String(36), nullable=False, index=True)
    parent_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)  # 父评论 ID，用于回复
    
    # 状态
    is_approved: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)  # 是否审核通过
    is_deleted: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    
    # 统计
    like_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    
    # 时间字段
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=func.now(), onupdate=func.now(), nullable=False
    )
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    def is_approved_comment(self) -> bool:
        """是否已审核通过"""
        return self.is_approved

    def is_reply(self) -> bool:
        """是否为回复"""
        return self.parent_id is not None
