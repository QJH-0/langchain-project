"""额度管理相关模型"""

from datetime import datetime
from typing import Optional
from sqlalchemy import String, Integer, DateTime, ForeignKey, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from wxai.db.session import Base


class QuotaUsage(Base):
    """额度使用记录表"""

    __tablename__ = "quota_usages"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    user_id: Mapped[str] = mapped_column(String(100), nullable=False, comment="用户 ID")
    role: Mapped[str] = mapped_column(String(50), nullable=False, comment="用户角色")
    
    # 使用量
    tokens_used: Mapped[int] = mapped_column(Integer, default=0, comment="使用的 token 数")
    request_count: Mapped[int] = mapped_column(Integer, default=0, comment="请求次数")
    
    # 日期
    usage_date: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, index=True, comment="使用日期"
    )
    
    # 时间戳
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now(), comment="创建时间")
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=func.now(), onupdate=func.now(), comment="更新时间"
    )

    __table_args__ = (
        Index("idx_user_date", "user_id", "usage_date"),
        {"comment": "额度使用记录表"}
    )
