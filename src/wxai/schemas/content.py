"""内容管理相关 Schema

包含博客、分类、标签、项目、页面、文件的请求和响应模型。
"""

from datetime import datetime, date
from typing import Optional, Any

from pydantic import BaseModel, Field, field_validator


# ==================== 分类 ====================

class CategoryBase(BaseModel):
    name: str = Field(..., max_length=100, description="分类名称")
    slug: str = Field(..., max_length=100, description="URL 标识")
    description: Optional[str] = Field(None, max_length=500)
    sort_order: int = Field(0, description="排序权重")
    is_active: bool = Field(True)


class CategoryCreate(CategoryBase):
    pass


class CategoryUpdate(BaseModel):
    name: Optional[str] = Field(None, max_length=100)
    slug: Optional[str] = Field(None, max_length=100)
    description: Optional[str] = Field(None, max_length=500)
    sort_order: Optional[int] = None
    is_active: Optional[bool] = None


class CategoryResponse(CategoryBase):
    id: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class CategoryListResponse(BaseModel):
    items: list[CategoryResponse] = []
    total: int = 0


# ==================== 标签 ====================

class TagBase(BaseModel):
    name: str = Field(..., max_length=100, description="标签名称")
    slug: str = Field(..., max_length=100, description="URL 标识")


class TagCreate(TagBase):
    pass


class TagResponse(TagBase):
    id: int
    created_at: datetime

    class Config:
        from_attributes = True


class TagListResponse(BaseModel):
    items: list[TagResponse] = []
    total: int = 0


# ==================== 博客 ====================

class BlogBase(BaseModel):
    title: str = Field(..., max_length=200, description="标题")
    slug: str = Field(..., max_length=200, description="URL 标识")
    summary: Optional[str] = Field(None, max_length=500)
    content: str = Field(..., description="正文 (Markdown)")
    category_id: Optional[int] = Field(None, description="分类 ID")
    tags: list[str] = Field(default_factory=list, description="标签名称列表")
    cover_url: Optional[str] = Field(None, max_length=500)
    seo_title: Optional[str] = Field(None, max_length=200)
    seo_description: Optional[str] = Field(None, max_length=500)
    seo_keywords: Optional[str] = Field(None, max_length=500)
    status: str = Field("draft", description="状态: draft/published/archived")
    visible: bool = Field(True)


class BlogCreate(BlogBase):
    pass


class BlogUpdate(BaseModel):
    title: Optional[str] = Field(None, max_length=200)
    slug: Optional[str] = Field(None, max_length=200)
    summary: Optional[str] = Field(None, max_length=500)
    content: Optional[str] = None
    category_id: Optional[int] = None
    tags: Optional[list[str]] = None
    cover_url: Optional[str] = Field(None, max_length=500)
    seo_title: Optional[str] = Field(None, max_length=200)
    seo_description: Optional[str] = Field(None, max_length=500)
    seo_keywords: Optional[str] = Field(None, max_length=500)
    status: Optional[str] = None
    visible: Optional[bool] = None


class BlogStatusUpdate(BaseModel):
    status: str = Field(..., description="新状态: draft/published/archived")


class BlogResponse(BaseModel):
    id: int
    title: str
    slug: str
    summary: Optional[str] = None
    content: str = ""
    category_id: Optional[int] = None
    category_name: Optional[str] = None
    tags: list[str] = []
    cover_url: Optional[str] = None
    status: str = "draft"
    visible: bool = True
    view_count: int = 0
    reading_time: int = 0
    seo_title: Optional[str] = None
    seo_description: Optional[str] = None
    published_at: Optional[datetime] = None
    created_by: Optional[int] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class BlogListResponse(BaseModel):
    items: list[BlogResponse] = []
    total: int = 0
    page: int = 1
    page_size: int = 10


class BlogListItem(BaseModel):
    """博客列表项（精简版，不含正文）"""
    id: int
    title: str
    slug: str
    summary: Optional[str] = None
    category_id: Optional[int] = None
    category_name: Optional[str] = None
    tags: list[str] = []
    cover_url: Optional[str] = None
    status: str = "draft"
    view_count: int = 0
    reading_time: int = 0
    published_at: Optional[datetime] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


# ==================== 项目 ====================

class ProjectBase(BaseModel):
    title: str = Field(..., max_length=200, description="项目名称")
    slug: str = Field(..., max_length=200, description="URL 标识")
    description: str = Field(..., description="项目描述")
    content: Optional[str] = Field(None, description="项目详情 (Markdown)")
    tech_stack: list[str] = Field(default_factory=list, description="技术栈列表")
    github_url: Optional[str] = Field(None, max_length=500)
    demo_url: Optional[str] = Field(None, max_length=500)
    cover_url: Optional[str] = Field(None, max_length=500)
    status: str = Field("draft", description="状态: draft/published/archived")
    visible: bool = Field(True)
    featured: bool = Field(False)
    order_index: int = Field(0)
    stars: int = Field(0)
    start_date: Optional[date] = None
    end_date: Optional[date] = None


class ProjectCreate(ProjectBase):
    pass


class ProjectUpdate(BaseModel):
    title: Optional[str] = Field(None, max_length=200)
    slug: Optional[str] = Field(None, max_length=200)
    description: Optional[str] = None
    content: Optional[str] = None
    tech_stack: Optional[list[str]] = None
    github_url: Optional[str] = Field(None, max_length=500)
    demo_url: Optional[str] = Field(None, max_length=500)
    cover_url: Optional[str] = Field(None, max_length=500)
    status: Optional[str] = None
    visible: Optional[bool] = None
    featured: Optional[bool] = None
    order_index: Optional[int] = None
    stars: Optional[int] = None
    start_date: Optional[date] = None
    end_date: Optional[date] = None


class ProjectResponse(BaseModel):
    id: int
    title: str
    slug: str
    description: str = ""
    content: Optional[str] = None
    tech_stack: list[str] = []
    github_url: Optional[str] = None
    demo_url: Optional[str] = None
    cover_url: Optional[str] = None
    status: str = "draft"
    visible: bool = True
    featured: bool = False
    order_index: int = 0
    stars: int = 0
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    published_at: Optional[datetime] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class ProjectListResponse(BaseModel):
    items: list[ProjectResponse] = []
    total: int = 0
    page: int = 1
    page_size: int = 10


# ==================== 页面 ====================

class PageBase(BaseModel):
    title: str = Field(..., max_length=200, description="页面标题")
    slug: str = Field(..., max_length=100, description="页面标识")
    content: dict = Field(..., description="页面内容 (JSONB)")
    seo_title: Optional[str] = Field(None, max_length=200)
    seo_description: Optional[str] = Field(None, max_length=500)
    is_published: bool = Field(False)


class PageCreate(PageBase):
    pass


class PageUpdate(BaseModel):
    title: Optional[str] = Field(None, max_length=200)
    slug: Optional[str] = Field(None, max_length=100)
    content: Optional[dict] = None
    seo_title: Optional[str] = Field(None, max_length=200)
    seo_description: Optional[str] = Field(None, max_length=500)
    is_published: Optional[bool] = None


class PageResponse(PageBase):
    id: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


# ==================== 文件 ====================

class FileResponse(BaseModel):
    id: int
    filename: str
    original_filename: str
    mime_type: str
    file_size: int
    storage_url: str
    thumbnail_urls: Optional[dict] = None
    created_at: datetime

    class Config:
        from_attributes = True


class FileListResponse(BaseModel):
    items: list[FileResponse] = []
    total: int = 0
