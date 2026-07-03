"""项目管理相关 Schema"""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class ProjectBase(BaseModel):
    """项目基础信息"""
    title: str = Field(..., min_length=1, max_length=200, description="项目标题")
    slug: str = Field(..., min_length=1, max_length=200, description="URL 友好的标识")
    description: str = Field(..., min_length=1, description="项目描述")
    cover_url: str | None = Field(None, max_length=500, description="封面图 URL")
    tech_stack: list[str] = Field(default_factory=list, description="技术栈列表")
    github_url: str | None = Field(None, max_length=500, description="GitHub 链接")
    demo_url: str | None = Field(None, max_length=500, description="演示链接")
    started_at: datetime | None = Field(None, description="开始时间")
    completed_at: datetime | None = Field(None, description="完成时间")


class ProjectCreate(ProjectBase):
    """项目创建"""
    status: str = Field(default="planning", description="状态：planning, in_progress, completed, archived")


class ProjectUpdate(BaseModel):
    """项目更新"""
    title: str | None = Field(None, min_length=1, max_length=200, description="项目标题")
    slug: str | None = Field(None, min_length=1, max_length=200, description="URL 友好的标识")
    description: str | None = Field(None, min_length=1, description="项目描述")
    cover_url: str | None = Field(None, max_length=500, description="封面图 URL")
    tech_stack: list[str] | None = Field(None, description="技术栈列表")
    github_url: str | None = Field(None, max_length=500, description="GitHub 链接")
    demo_url: str | None = Field(None, max_length=500, description="演示链接")
    started_at: datetime | None = Field(None, description="开始时间")
    completed_at: datetime | None = Field(None, description="完成时间")
    status: str | None = Field(None, description="状态：planning, in_progress, completed, archived")
    is_featured: bool | None = Field(None, description="是否精选")
    is_pinned: bool | None = Field(None, description="是否置顶")
    sort_order: int | None = Field(None, description="排序权重")


class ProjectResponse(BaseModel):
    """项目响应"""
    id: str
    title: str
    slug: str
    description: str
    cover_url: str | None
    tech_stack: list[str]
    github_url: str | None
    demo_url: str | None
    started_at: datetime | None
    completed_at: datetime | None
    status: str
    is_featured: bool
    is_pinned: bool
    sort_order: int
    star_count: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class ProjectListResponse(BaseModel):
    """项目列表响应（简化版）"""
    id: str
    title: str
    slug: str
    description: str
    cover_url: str | None
    tech_stack: list[str]
    github_url: str | None
    demo_url: str | None
    status: str
    is_featured: bool
    is_pinned: bool
    sort_order: int
    star_count: int
    created_at: datetime

    class Config:
        from_attributes = True
