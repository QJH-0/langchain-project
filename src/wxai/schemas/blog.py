"""博客管理相关 Schema"""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class CategoryBase(BaseModel):
    """分类基础信息"""
    name: str = Field(..., min_length=1, max_length=50, description="分类名称")
    slug: str = Field(..., min_length=1, max_length=50, description="URL 友好的标识")
    description: str | None = Field(None, max_length=255, description="分类描述")
    parent_id: str | None = Field(None, description="父分类 ID")
    sort_order: int = Field(default=0, description="排序权重")


class CategoryCreate(CategoryBase):
    """分类创建"""
    pass


class CategoryUpdate(BaseModel):
    """分类更新"""
    name: str | None = Field(None, min_length=1, max_length=50, description="分类名称")
    slug: str | None = Field(None, min_length=1, max_length=50, description="URL 友好的标识")
    description: str | None = Field(None, max_length=255, description="分类描述")
    parent_id: str | None = Field(None, description="父分类 ID")
    sort_order: int | None = Field(None, description="排序权重")
    is_active: bool | None = Field(None, description="是否激活")


class CategoryResponse(BaseModel):
    """分类响应"""
    id: str
    name: str
    slug: str
    description: str | None
    parent_id: str | None
    sort_order: int
    is_active: bool

    class Config:
        from_attributes = True


class TagBase(BaseModel):
    """标签基础信息"""
    name: str = Field(..., min_length=1, max_length=50, description="标签名称")
    slug: str = Field(..., min_length=1, max_length=50, description="URL 友好的标识")
    description: str | None = Field(None, max_length=255, description="标签描述")


class TagCreate(TagBase):
    """标签创建"""
    pass


class TagUpdate(BaseModel):
    """标签更新"""
    name: str | None = Field(None, min_length=1, max_length=50, description="标签名称")
    slug: str | None = Field(None, min_length=1, max_length=50, description="URL 友好的标识")
    description: str | None = Field(None, max_length=255, description="标签描述")
    is_active: bool | None = Field(None, description="是否激活")


class TagResponse(BaseModel):
    """标签响应"""
    id: str
    name: str
    slug: str
    description: str | None
    is_active: bool

    class Config:
        from_attributes = True


class BlogBase(BaseModel):
    """博客基础信息"""
    title: str = Field(..., min_length=1, max_length=200, description="文章标题")
    slug: str = Field(..., min_length=1, max_length=200, description="URL 友好的标识")
    content: str = Field(..., min_length=1, description="文章内容（Markdown）")
    excerpt: str | None = Field(None, description="文章摘要")
    cover_url: str | None = Field(None, max_length=500, description="封面图 URL")
    meta_title: str | None = Field(None, max_length=200, description="SEO 标题")
    meta_description: str | None = Field(None, max_length=500, description="SEO 描述")
    meta_keywords: str | None = Field(None, max_length=255, description="SEO 关键词")


class BlogCreate(BlogBase):
    """博客创建"""
    category_ids: list[str] = Field(default_factory=list, description="分类 ID 列表")
    tag_ids: list[str] = Field(default_factory=list, description="标签 ID 列表")


class BlogUpdate(BaseModel):
    """博客更新"""
    title: str | None = Field(None, min_length=1, max_length=200, description="文章标题")
    slug: str | None = Field(None, min_length=1, max_length=200, description="URL 友好的标识")
    content: str | None = Field(None, min_length=1, description="文章内容（Markdown）")
    excerpt: str | None = Field(None, description="文章摘要")
    cover_url: str | None = Field(None, max_length=500, description="封面图 URL")
    status: str | None = Field(None, description="状态：draft, published, archived")
    meta_title: str | None = Field(None, max_length=200, description="SEO 标题")
    meta_description: str | None = Field(None, max_length=500, description="SEO 描述")
    meta_keywords: str | None = Field(None, max_length=255, description="SEO 关键词")
    category_ids: list[str] | None = Field(None, description="分类 ID 列表")
    tag_ids: list[str] | None = Field(None, description="标签 ID 列表")


class BlogResponse(BaseModel):
    """博客响应"""
    id: str
    title: str
    slug: str
    content: str
    excerpt: str | None
    cover_url: str | None
    author_id: str
    status: str
    view_count: int
    like_count: int
    reading_time: int
    published_at: datetime | None
    created_at: datetime
    updated_at: datetime
    categories: list[CategoryResponse] = Field(default_factory=list)
    tags: list[TagResponse] = Field(default_factory=list)

    class Config:
        from_attributes = True


class BlogListResponse(BaseModel):
    """博客列表响应（简化版）"""
    id: str
    title: str
    slug: str
    excerpt: str | None
    cover_url: str | None
    status: str
    view_count: int
    reading_time: int
    published_at: datetime | None
    created_at: datetime
    categories: list[CategoryResponse] = Field(default_factory=list)
    tags: list[TagResponse] = Field(default_factory=list)

    class Config:
        from_attributes = True


class BlogPublishRequest(BaseModel):
    """博客发布请求"""
    publish_at: datetime | None = Field(None, description="发布时间（为空则立即发布）")
