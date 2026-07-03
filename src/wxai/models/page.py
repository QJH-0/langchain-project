"""页面模型"""

from datetime import datetime
from typing import TYPE_CHECKING
from uuid import uuid4
import re

from sqlalchemy import Boolean, DateTime, JSON, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from wxai.db.session import Base

if TYPE_CHECKING:
    pass


class Page(Base):
    """静态页面模型"""

    __tablename__ = "pages"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    title: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    slug: Mapped[str] = mapped_column(String(200), unique=True, nullable=False, index=True)
    
    # 页面类型
    page_type: Mapped[str] = mapped_column(
        String(50), nullable=False, index=True
    )  # home, about, experience, contact, custom
    
    # 页面内容（JSONB 格式，支持灵活结构）
    content: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    
    # SEO 字段
    meta_title: Mapped[str | None] = mapped_column(String(200), nullable=True)
    meta_description: Mapped[str | None] = mapped_column(String(500), nullable=True)
    meta_keywords: Mapped[str | None] = mapped_column(String(255), nullable=True)
    
    # 状态
    is_published: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    
    # 时间字段
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=func.now(), onupdate=func.now(), nullable=False
    )
    
    # 软删除
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    def generate_slug(self, title: str | None = None) -> str:
        """生成 URL 友好的 slug"""
        if title:
            text = title
        else:
            text = self.title
        
        # 转小写，替换空格和特殊字符为连字符
        slug = re.sub(r'[^\w\s-]', '', text.lower())
        slug = re.sub(r'[-\s]+', '-', slug)
        return slug

    def is_published(self) -> bool:
        """是否已发布"""
        return self.is_published and self.published_at is not None
