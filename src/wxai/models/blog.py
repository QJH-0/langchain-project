"""博客相关模型"""

from datetime import datetime
from typing import TYPE_CHECKING
from uuid import uuid4
import re

from sqlalchemy import Boolean, DateTime, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from wxai.db.session import Base

if TYPE_CHECKING:
    from wxai.models.user import User


class Category(Base):
    """博客分类模型"""

    __tablename__ = "categories"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    name: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, index=True)
    slug: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, index=True)
    description: Mapped[str] = mapped_column(String(255), nullable=True)
    parent_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    sort_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    # 关系
    blogs: Mapped[list["Blog"]] = relationship(
        "Blog", secondary="blog_categories", back_populates="categories", lazy="selectin"
    )


class Tag(Base):
    """博客标签模型"""

    __tablename__ = "tags"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    name: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, index=True)
    slug: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, index=True)
    description: Mapped[str] = mapped_column(String(255), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    # 关系
    blogs: Mapped[list["Blog"]] = relationship(
        "Blog", secondary="blog_tags", back_populates="tags", lazy="selectin"
    )


class Blog(Base):
    """博客文章模型"""

    __tablename__ = "blogs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    title: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    slug: Mapped[str] = mapped_column(String(200), unique=True, nullable=False, index=True)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    excerpt: Mapped[str] = mapped_column(Text, nullable=True)
    cover_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    
    # 作者信息
    author_id: Mapped[str] = mapped_column(String(36), nullable=False, index=True)
    
    # SEO 字段
    meta_title: Mapped[str | None] = mapped_column(String(200), nullable=True)
    meta_description: Mapped[str | None] = mapped_column(String(500), nullable=True)
    meta_keywords: Mapped[str | None] = mapped_column(String(255), nullable=True)
    
    # 状态管理
    status: Mapped[str] = mapped_column(
        String(20), default="draft", nullable=False, index=True
    )  # draft, published, archived
    
    # 统计字段
    view_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    like_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    reading_time: Mapped[int] = mapped_column(Integer, default=0, nullable=False)  # 分钟
    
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

    # 关系
    categories: Mapped[list["Category"]] = relationship(
        "Category", secondary="blog_categories", back_populates="blogs", lazy="selectin"
    )
    tags: Mapped[list["Tag"]] = relationship(
        "Tag", secondary="blog_tags", back_populates="blogs", lazy="selectin"
    )

    def calculate_reading_time(self) -> int:
        """计算阅读时间（中文 300 字/分钟，英文 200 词/分钟）"""
        if not self.content:
            return 0
        
        # 统计中文字符
        chinese_chars = len(re.findall(r'[\u4e00-\u9fff]', self.content))
        # 统计英文单词
        english_words = len(re.findall(r'\b[a-zA-Z]+\b', self.content))
        
        # 计算时间（分钟）
        chinese_time = chinese_chars / 300
        english_time = english_words / 200
        
        return int(chinese_time + english_time) or 1  # 至少 1 分钟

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
        return self.status == "published" and self.published_at is not None

    def is_draft(self) -> bool:
        """是否为草稿"""
        return self.status == "draft"


# 关联表
from sqlalchemy import Table, Column, ForeignKey

blog_categories = Table(
    "blog_categories",
    Base.metadata,
    Column("blog_id", String(36), ForeignKey("blogs.id", ondelete="CASCADE"), primary_key=True),
    Column("category_id", String(36), ForeignKey("categories.id", ondelete="CASCADE"), primary_key=True),
)

blog_tags = Table(
    "blog_tags",
    Base.metadata,
    Column("blog_id", String(36), ForeignKey("blogs.id", ondelete="CASCADE"), primary_key=True),
    Column("tag_id", String(36), ForeignKey("tags.id", ondelete="CASCADE"), primary_key=True),
)
