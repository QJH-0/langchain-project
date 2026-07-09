"""内容管理模型

包含博客、分类、标签、项目、页面、文件等内容管理相关的数据模型。
"""

from datetime import datetime, date
from typing import Optional

from sqlalchemy import (
    String, Text, Integer, Boolean, DateTime, Date, JSON, Float,
    ForeignKey, Index, Table, Column,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from wxai.db.session import Base


# ==================== 博客-标签 多对多关联表 ====================

blog_tags = Table(
    "blog_tags",
    Base.metadata,
    Column("blog_id", Integer, ForeignKey("blogs.id", ondelete="CASCADE"), primary_key=True),
    Column("tag_id", Integer, ForeignKey("tags.id", ondelete="CASCADE"), primary_key=True),
    Index("idx_blog_tags_blog_id", "blog_id"),
    Index("idx_blog_tags_tag_id", "tag_id"),
)


# ==================== 分类 ====================

class Category(Base):
    """分类表"""

    __tablename__ = "categories"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False, comment="分类名称")
    slug: Mapped[str] = mapped_column(String(100), unique=True, index=True, comment="URL 标识")
    description: Mapped[Optional[str]] = mapped_column(String(500), comment="描述")
    sort_order: Mapped[int] = mapped_column(Integer, default=0, comment="排序权重")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, comment="是否启用")

    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now(), comment="创建时间")
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=func.now(), onupdate=func.now(), comment="更新时间"
    )

    # 关系
    blogs: Mapped[list["Blog"]] = relationship("Blog", back_populates="category")

    __table_args__ = (
        {"comment": "分类表"},
    )


# ==================== 标签 ====================

class Tag(Base):
    """标签表"""

    __tablename__ = "tags"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False, comment="标签名称")
    slug: Mapped[str] = mapped_column(String(100), unique=True, index=True, comment="URL 标识")

    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now(), comment="创建时间")

    # 关系
    blogs: Mapped[list["Blog"]] = relationship("Blog", secondary=blog_tags, back_populates="tags")

    __table_args__ = (
        {"comment": "标签表"},
    )


# ==================== 博客 ====================

class Blog(Base):
    """博客文章表"""

    __tablename__ = "blogs"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False, index=True, comment="标题")
    slug: Mapped[str] = mapped_column(String(200), unique=True, index=True, comment="URL 标识")

    summary: Mapped[Optional[str]] = mapped_column(String(500), comment="摘要")
    content: Mapped[str] = mapped_column(Text, nullable=False, comment="正文 (Markdown)")

    # 分类和标签
    category_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("categories.id", ondelete="SET NULL"), index=True, comment="分类 ID"
    )

    # 状态
    status: Mapped[str] = mapped_column(
        String(20), default="draft", index=True, comment="状态: draft/published/archived"
    )
    visible: Mapped[bool] = mapped_column(Boolean, default=True, comment="是否可见")
    is_deleted: Mapped[bool] = mapped_column(Boolean, default=False, comment="软删除标记")

    # 媒体
    cover_url: Mapped[Optional[str]] = mapped_column(String(500), comment="封面图 URL")

    # 统计
    reading_time: Mapped[int] = mapped_column(Integer, default=0, comment="阅读时间（分钟）")
    view_count: Mapped[int] = mapped_column(Integer, default=0, comment="浏览量")

    # SEO
    seo_title: Mapped[Optional[str]] = mapped_column(String(200), comment="SEO 标题")
    seo_description: Mapped[Optional[str]] = mapped_column(String(500), comment="SEO 描述")
    seo_keywords: Mapped[Optional[str]] = mapped_column(String(500), comment="SEO 关键词")

    # 时间
    published_at: Mapped[Optional[datetime]] = mapped_column(DateTime, index=True, comment="发布时间")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now(), comment="创建时间")
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=func.now(), onupdate=func.now(), comment="更新时间"
    )

    # 作者
    created_by: Mapped[Optional[int]] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), index=True, comment="创建者 ID"
    )

    # 关系
    author: Mapped[Optional["User"]] = relationship("User", back_populates="blogs")
    category: Mapped[Optional["Category"]] = relationship("Category", back_populates="blogs")
    tags: Mapped[list["Tag"]] = relationship("Tag", secondary=blog_tags, back_populates="blogs")

    __table_args__ = (
        Index("idx_blog_status_visible", "status", "visible"),
        Index("idx_blog_published_at", "published_at"),
        Index("idx_blog_created_by", "created_by"),
        {"comment": "博客文章表"},
    )


# ==================== 项目 ====================

class Project(Base):
    """项目表"""

    __tablename__ = "projects"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False, index=True, comment="项目名称")
    slug: Mapped[str] = mapped_column(String(200), unique=True, index=True, comment="URL 标识")

    description: Mapped[str] = mapped_column(Text, nullable=False, comment="项目描述")
    content: Mapped[Optional[str]] = mapped_column(Text, comment="项目详情 (Markdown)")

    # 技术信息
    tech_stack: Mapped[list] = mapped_column(JSON, default=list, comment="技术栈标签列表")
    github_url: Mapped[Optional[str]] = mapped_column(String(500), comment="GitHub 链接")
    demo_url: Mapped[Optional[str]] = mapped_column(String(500), comment="Demo 链接")

    # 媒体
    cover_url: Mapped[Optional[str]] = mapped_column(String(500), comment="封面图 URL")

    # 状态
    status: Mapped[str] = mapped_column(
        String(20), default="draft", comment="状态: draft/published/archived"
    )
    visible: Mapped[bool] = mapped_column(Boolean, default=True, comment="是否可见")
    featured: Mapped[bool] = mapped_column(Boolean, default=False, index=True, comment="是否精选")
    is_deleted: Mapped[bool] = mapped_column(Boolean, default=False, comment="软删除")

    # 排序和统计
    order_index: Mapped[int] = mapped_column(Integer, default=0, comment="排序权重")
    stars: Mapped[int] = mapped_column(Integer, default=0, comment="GitHub 星标数")

    # 时间线
    start_date: Mapped[Optional[date]] = mapped_column(Date, comment="开始时间")
    end_date: Mapped[Optional[date]] = mapped_column(Date, comment="完成时间")

    # 时间戳
    published_at: Mapped[Optional[datetime]] = mapped_column(DateTime, index=True, comment="发布时间")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now(), comment="创建时间")
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=func.now(), onupdate=func.now(), comment="更新时间"
    )

    # 创建者
    created_by: Mapped[Optional[int]] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), comment="创建者 ID"
    )

    __table_args__ = (
        Index("idx_project_status_visible", "status", "visible"),
        Index("idx_project_featured", "featured"),
        {"comment": "项目表"},
    )


# ==================== 页面 ====================

class Page(Base):
    """静态页面表"""

    __tablename__ = "pages"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False, comment="页面标题")
    slug: Mapped[str] = mapped_column(
        String(100), unique=True, index=True, comment="页面标识: home/about/contact..."
    )

    content: Mapped[dict] = mapped_column(JSON, nullable=False, comment="页面内容 (JSONB)")

    # SEO
    seo_title: Mapped[Optional[str]] = mapped_column(String(200), comment="SEO 标题")
    seo_description: Mapped[Optional[str]] = mapped_column(String(500), comment="SEO 描述")

    # 状态
    is_published: Mapped[bool] = mapped_column(Boolean, default=False, comment="是否发布")

    # 时间戳
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now(), comment="创建时间")
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=func.now(), onupdate=func.now(), comment="更新时间"
    )

    __table_args__ = (
        {"comment": "静态页面表"},
    )


# ==================== 文件 ====================

class File(Base):
    """文件表"""

    __tablename__ = "files"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    filename: Mapped[str] = mapped_column(String(255), nullable=False, comment="存储文件名")
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False, comment="原始文件名")
    mime_type: Mapped[str] = mapped_column(String(100), nullable=False, comment="MIME 类型")
    file_size: Mapped[int] = mapped_column(Integer, nullable=False, comment="文件大小 (bytes)")

    # 去重
    content_hash: Mapped[Optional[str]] = mapped_column(String(64), index=True, comment="SHA-256 哈希")

    # 存储
    storage_key: Mapped[str] = mapped_column(String(500), unique=True, comment="MinIO/S3 存储键")
    storage_url: Mapped[str] = mapped_column(String(1000), nullable=False, comment="访问 URL")

    # 缩略图
    thumbnail_urls: Mapped[Optional[dict]] = mapped_column(JSON, comment="缩略图 {small, medium, large}")

    # 上传者
    uploaded_by: Mapped[Optional[int]] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), index=True, comment="上传者 ID"
    )

    # 时间戳
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now(), comment="创建时间")

    __table_args__ = (
        Index("idx_file_content_hash", "content_hash"),
        {"comment": "文件表"},
    )


# 前向引用（避免循环导入问题）
from wxai.models.user import User  # noqa: E402, F401
