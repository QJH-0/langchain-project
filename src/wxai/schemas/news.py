"""新闻采集相关Schema"""

from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field, HttpUrl, field_validator


class NewsSourceBase(BaseModel):
    """新闻数据源基础Schema"""
    name: str = Field(..., min_length=1, max_length=200, description="数据源名称")
    url: str = Field(..., min_length=1, max_length=500, description="数据源URL")
    source_type: str = Field(..., pattern="^(rss|html|api)$", description="数据源类型")
    selector_title: Optional[str] = Field(None, max_length=500, description="标题选择器")
    selector_content: Optional[str] = Field(None, description="正文选择器")
    selector_author: Optional[str] = Field(None, max_length=500, description="作者选择器")
    selector_time: Optional[str] = Field(None, max_length=500, description="时间选择器")
    selector_image: Optional[str] = Field(None, max_length=500, description="图片选择器")
    headers: Optional[dict] = Field(None, description="请求头")
    encoding: Optional[str] = Field(None, max_length=50, description="编码")
    timeout: int = Field(default=30, ge=1, le=300, description="超时时间（秒）")
    keywords: Optional[List[str]] = Field(None, description="关键词列表")
    keyword_match_mode: str = Field(default="any", pattern="^(any|all|exact)$", description="匹配模式")
    category: Optional[str] = Field(None, max_length=100, description="默认分类")
    is_active: bool = Field(default=True, description="是否启用")
    priority: int = Field(default=0, ge=0, le=100, description="优先级")


class NewsSourceCreate(NewsSourceBase):
    """创建新闻数据源"""
    pass


class NewsSourceUpdate(BaseModel):
    """更新新闻数据源"""
    name: Optional[str] = Field(None, min_length=1, max_length=200, description="数据源名称")
    url: Optional[str] = Field(None, min_length=1, max_length=500, description="数据源URL")
    source_type: Optional[str] = Field(None, pattern="^(rss|html|api)$", description="数据源类型")
    selector_title: Optional[str] = Field(None, max_length=500, description="标题选择器")
    selector_content: Optional[str] = Field(None, description="正文选择器")
    selector_author: Optional[str] = Field(None, max_length=500, description="作者选择器")
    selector_time: Optional[str] = Field(None, max_length=500, description="时间选择器")
    selector_image: Optional[str] = Field(None, max_length=500, description="图片选择器")
    headers: Optional[dict] = Field(None, description="请求头")
    encoding: Optional[str] = Field(None, max_length=50, description="编码")
    timeout: Optional[int] = Field(None, ge=1, le=300, description="超时时间（秒）")
    keywords: Optional[List[str]] = Field(None, description="关键词列表")
    keyword_match_mode: Optional[str] = Field(None, pattern="^(any|all|exact)$", description="匹配模式")
    is_active: Optional[bool] = Field(None, description="是否启用")
    priority: Optional[int] = Field(None, ge=0, le=100, description="优先级")


class NewsSourceResponse(NewsSourceBase):
    """新闻数据源响应"""
    id: int
    success_count: int
    failure_count: int
    last_crawl_time: Optional[datetime]
    last_error: Optional[str]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class NewsSourceStats(BaseModel):
    """新闻数据源统计"""
    id: int
    name: str
    success_count: int
    failure_count: int
    success_rate: float
    last_crawl_time: Optional[datetime]
    last_error: Optional[str]


class NewsArticleBase(BaseModel):
    """新闻文章基础Schema"""
    source_id: int = Field(..., description="数据源ID")
    original_url: str = Field(..., min_length=1, max_length=1000, description="原始URL")
    original_title: str = Field(..., min_length=1, max_length=500, description="原始标题")
    title: str = Field(..., min_length=1, max_length=500, description="清洗后标题")
    content: str = Field(..., min_length=1, description="清洗后正文（Markdown）")
    author: Optional[str] = Field(None, max_length=200, description="作者")
    publish_time: Optional[datetime] = Field(None, description="发布时间")
    images: Optional[List[str]] = Field(None, description="图片URL列表")
    cover_image: Optional[str] = Field(None, max_length=500, description="封面图URL")
    matched_keywords: Optional[List[str]] = Field(None, description="命中的关键词")
    keyword_score: Optional[float] = Field(None, ge=0, le=1, description="关键词匹配得分")
    category: Optional[str] = Field(None, max_length=100, description="文章分类")
    language: Optional[str] = Field(None, max_length=10, description="文章语言（ISO 639-1）")


class NewsArticleCreate(NewsArticleBase):
    """创建新闻文章"""
    pass


class NewsArticleUpdate(BaseModel):
    """更新新闻文章"""
    title: Optional[str] = Field(None, min_length=1, max_length=500, description="清洗后标题")
    content: Optional[str] = Field(None, min_length=1, description="清洗后正文（Markdown）")
    author: Optional[str] = Field(None, max_length=200, description="作者")
    publish_time: Optional[datetime] = Field(None, description="发布时间")
    images: Optional[List[str]] = Field(None, description="图片URL列表")
    cover_image: Optional[str] = Field(None, max_length=500, description="封面图URL")
    status: Optional[str] = Field(None, pattern="^(pending|processing|completed|failed)$", description="状态")
    error_message: Optional[str] = Field(None, description="错误信息")


class NewsArticleResponse(NewsArticleBase):
    """新闻文章响应"""
    id: int
    url_hash: str
    title_hash: str
    content_hash: Optional[str]
    status: str
    error_message: Optional[str]
    ai_processed: bool
    ai_generated_id: Optional[int]
    wechat_published: bool
    wechat_draft_id: Optional[str]
    created_at: datetime
    updated_at: datetime
    source: NewsSourceResponse

    class Config:
        from_attributes = True


class NewsArticleList(BaseModel):
    """新闻文章列表项"""
    id: int
    title: str
    original_url: str
    author: Optional[str]
    publish_time: Optional[datetime]
    status: str
    ai_processed: bool
    wechat_published: bool
    created_at: datetime
    source_name: str

    class Config:
        from_attributes = True


class CrawlTaskRequest(BaseModel):
    """采集任务请求"""
    source_id: Optional[int] = Field(None, description="指定数据源ID，不指定则采集所有启用的源")
    force: bool = Field(default=False, description="是否强制重新采集")


class CrawlTaskResponse(BaseModel):
    """采集任务响应"""
    task_id: str
    status: str
    message: str


class CrawlStats(BaseModel):
    """采集统计"""
    total_sources: int
    active_sources: int
    total_articles: int
    pending_articles: int
    processing_articles: int
    completed_articles: int
    failed_articles: int
    success_rate: float


class DeduplicationResult(BaseModel):
    """去重结果"""
    is_duplicate: bool
    duplicate_id: Optional[int]
    similarity: float
    reason: str
