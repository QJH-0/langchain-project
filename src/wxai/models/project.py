"""项目模型"""

from datetime import datetime
from typing import TYPE_CHECKING
from uuid import uuid4
import re

from sqlalchemy import Boolean, DateTime, Integer, JSON, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from wxai.db.session import Base

if TYPE_CHECKING:
    pass


class Project(Base):
    """项目作品模型"""

    __tablename__ = "projects"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    title: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    slug: Mapped[str] = mapped_column(String(200), unique=True, nullable=False, index=True)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    cover_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    
    # 技术栈（JSON 数组）
    tech_stack: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    
    # 链接
    github_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    demo_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    
    # 时间线
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    
    # 状态
    status: Mapped[str] = mapped_column(
        String(20), default="planning", nullable=False, index=True
    )  # planning, in_progress, completed, archived
    
    # 展示控制
    is_featured: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_pinned: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    sort_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    
    # 统计
    star_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    
    # 时间字段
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

    def is_active(self) -> bool:
        """是否为活跃项目"""
        return self.status in ["planning", "in_progress"]

    def is_completed(self) -> bool:
        """是否已完成"""
        return self.status == "completed"

    def validate_github_url(self) -> bool:
        """验证 GitHub URL 格式"""
        if not self.github_url:
            return True
        pattern = r'^https?://(www\.)?github\.com/[\w-]+/[\w-]+/?$'
        return bool(re.match(pattern, self.github_url))

    def get_github_owner_repo(self) -> tuple[str, str] | None:
        """从 GitHub URL 提取 owner 和 repo"""
        if not self.github_url or not self.validate_github_url():
            return None
        parts = self.github_url.rstrip('/').split('/')
        return parts[-2], parts[-1]
