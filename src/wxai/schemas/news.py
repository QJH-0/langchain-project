"""新闻采集相关 Schema"""

from datetime import datetime
from typing import Optional, Any

from pydantic import BaseModel, Field


# ==================== 数据源 ====================

class NewsSourceBase(BaseModel):
    name: str = Field(..., max_length=100, description="数据源名称")
    source_type: str = Field(..., description="类型: rss/api/web")
    url: str = Field(..., max_length=2000, description="数据源 URL")
    config: Optional[dict] = Field(None, description="采集配置")
    keywords: list[str] = Field(default_factory=list, description="监控关键词")
    crawl_frequency: str = Field("hourly", description="采集频率")
    cron_expression: Optional[str] = Field(None, max_length=100)
    is_active: bool = Field(True)


class NewsSourceCreate(NewsSourceBase):
    pass


class NewsSourceUpdate(BaseModel):
    name: Optional[str] = Field(None, max_length=100)
    url: Optional[str] = Field(None, max_length=2000)
    config: Optional[dict] = None
    keywords: Optional[list[str]] = None
    crawl_frequency: Optional[str] = None
    cron_expression: Optional[str] = Field(None, max_length=100)
    is_active: Optional[bool] = None


class NewsSourceResponse(NewsSourceBase):
    id: int
    last_crawled_at: Optional[datetime] = None
    last_status: Optional[str] = None
    last_error: Optional[str] = None
    success_count: int = 0
    failure_count: int = 0
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class NewsSourceListResponse(BaseModel):
    items: list[NewsSourceResponse] = []
    total: int = 0


# ==================== 新闻文章 ====================

class NewsArticleResponse(BaseModel):
    id: int
    source_id: Optional[int] = None
    title: str
    original_content: str = ""
    processed_content: Optional[str] = None
    source_url: str = ""
    source_name: Optional[str] = None
    author: Optional[str] = None
    published_at: Optional[datetime] = None
    status: str = "pending"
    keywords: list[str] = []
    ai_summary: Optional[str] = None
    ai_titles: list[str] = []
    ai_content: Optional[dict] = None
    ai_tags: list[str] = []
    sentiment: Optional[str] = None
    wechat_draft_id: Optional[str] = None
    retry_count: int = 0
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class NewsArticleListResponse(BaseModel):
    items: list[NewsArticleResponse] = []
    total: int = 0
    page: int = 1
    page_size: int = 10
