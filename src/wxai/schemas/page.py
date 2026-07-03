"""页面管理相关 Schema"""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class PageBase(BaseModel):
    """页面基础信息"""
    title: str = Field(..., min_length=1, max_length=200, description="页面标题")
    slug: str = Field(..., min_length=1, max_length=200, description="URL 友好的标识")
    page_type: str = Field(..., min_length=1, max_length=50, description="页面类型：home, about, experience, contact, custom")
    content: dict = Field(..., description="页面内容（JSON 格式）")
    meta_title: str | None = Field(None, max_length=200, description="SEO 标题")
    meta_description: str | None = Field(None, max_length=500, description="SEO 描述")
    meta_keywords: str | None = Field(None, max_length=255, description="SEO 关键词")


class PageCreate(PageBase):
    """页面创建"""
    is_published: bool = Field(default=False, description="是否立即发布")


class PageUpdate(BaseModel):
    """页面更新"""
    title: str | None = Field(None, min_length=1, max_length=200, description="页面标题")
    slug: str | None = Field(None, min_length=1, max_length=200, description="URL 友好的标识")
    page_type: str | None = Field(None, min_length=1, max_length=50, description="页面类型")
    content: dict | None = Field(None, description="页面内容（JSON 格式）")
    meta_title: str | None = Field(None, max_length=200, description="SEO 标题")
    meta_description: str | None = Field(None, max_length=500, description="SEO 描述")
    meta_keywords: str | None = Field(None, max_length=255, description="SEO 关键词")
    is_published: bool | None = Field(None, description="是否发布")


class PageResponse(BaseModel):
    """页面响应"""
    id: str
    title: str
    slug: str
    page_type: str
    content: dict
    meta_title: str | None
    meta_description: str | None
    meta_keywords: str | None
    is_published: bool
    published_at: datetime | None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
