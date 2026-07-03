"""新闻采集相关模型"""

from datetime import datetime
from typing import Optional
from sqlalchemy import String, Text, Integer, Float, Boolean, DateTime, JSON, ForeignKey, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from src.wxai.db.session import Base


class NewsSource(Base):
    """新闻数据源配置表"""

    __tablename__ = "news_sources"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False, comment="数据源名称")
    url: Mapped[str] = mapped_column(String(500), nullable=False, comment="数据源URL（RSS/网页）")
    source_type: Mapped[str] = mapped_column(
        String(50), nullable=False, comment="数据源类型：rss/html/api"
    )
    
    # 采集配置
    selector_title: Mapped[Optional[str]] = mapped_column(String(500), comment="标题选择器")
    selector_content: Mapped[Optional[str]] = mapped_column(Text, comment="正文选择器")
    selector_author: Mapped[Optional[str]] = mapped_column(String(500), comment="作者选择器")
    selector_time: Mapped[Optional[str]] = mapped_column(String(500), comment="时间选择器")
    selector_image: Mapped[Optional[str]] = mapped_column(String(500), comment="图片选择器")
    
    # 请求配置
    headers: Mapped[Optional[dict]] = mapped_column(JSON, comment="请求头")
    encoding: Mapped[Optional[str]] = mapped_column(String(50), comment="编码")
    timeout: Mapped[int] = mapped_column(Integer, default=30, comment="超时时间（秒）")
    
    # 关键词配置
    keywords: Mapped[Optional[list[str]]] = mapped_column(JSON, comment="关键词列表")
    keyword_match_mode: Mapped[str] = mapped_column(
        String(20), default="any", comment="匹配模式：any/all/exact"
    )
    
    # 分类配置
    category: Mapped[Optional[str]] = mapped_column(String(100), comment="默认分类")
    
    # 状态
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, comment="是否启用")
    priority: Mapped[int] = mapped_column(Integer, default=0, comment="优先级（数字越大优先级越高）")
    
    # 监控统计
    success_count: Mapped[int] = mapped_column(Integer, default=0, comment="成功采集次数")
    failure_count: Mapped[int] = mapped_column(Integer, default=0, comment="失败采集次数")
    last_crawl_time: Mapped[Optional[datetime]] = mapped_column(DateTime, comment="最后采集时间")
    last_error: Mapped[Optional[str]] = mapped_column(Text, comment="最后错误信息")
    
    # 时间戳
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now(), comment="创建时间")
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=func.now(), onupdate=func.now(), comment="更新时间"
    )

    # 关系
    articles: Mapped[list["NewsArticle"]] = relationship(
        "NewsArticle", back_populates="source", cascade="all, delete-orphan"
    )

    __table_args__ = (
        Index("idx_news_source_active", "is_active"),
        Index("idx_news_source_priority", "priority"),
    )


class NewsArticle(Base):
    """新闻文章表"""

    __tablename__ = "news_articles"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    source_id: Mapped[int] = mapped_column(
        ForeignKey("news_sources.id", ondelete="CASCADE"), nullable=False, comment="数据源ID"
    )
    
    # 原始信息
    original_url: Mapped[str] = mapped_column(String(1000), nullable=False, comment="原始URL")
    original_title: Mapped[str] = mapped_column(String(500), nullable=False, comment="原始标题")
    
    # 提取内容
    title: Mapped[str] = mapped_column(String(500), nullable=False, comment="清洗后标题")
    content: Mapped[str] = mapped_column(Text, nullable=False, comment="清洗后正文（Markdown）")
    author: Mapped[Optional[str]] = mapped_column(String(200), comment="作者")
    publish_time: Mapped[Optional[datetime]] = mapped_column(DateTime, comment="发布时间")
    
    # 图片
    images: Mapped[Optional[list[str]]] = mapped_column(JSON, comment="图片URL列表")
    cover_image: Mapped[Optional[str]] = mapped_column(String(500), comment="封面图URL")
    
    # 去重
    url_hash: Mapped[str] = mapped_column(String(64), nullable=False, comment="URL的SHA256哈希")
    title_hash: Mapped[str] = mapped_column(String(64), nullable=False, comment="标题的SHA256哈希")
    content_hash: Mapped[Optional[str]] = mapped_column(String(64), comment="正文的SimHash")
    
    # 关键词匹配
    matched_keywords: Mapped[Optional[list[str]]] = mapped_column(JSON, comment="命中的关键词")
    keyword_score: Mapped[Optional[float]] = mapped_column(Float, comment="关键词匹配得分")
    
    # 分类和语言
    category: Mapped[Optional[str]] = mapped_column(String(100), comment="文章分类")
    language: Mapped[Optional[str]] = mapped_column(String(10), comment="文章语言（ISO 639-1）")
    
    # 处理状态
    status: Mapped[str] = mapped_column(
        String(20), default="pending", comment="状态：pending/processing/completed/failed"
    )
    error_message: Mapped[Optional[str]] = mapped_column(Text, comment="错误信息")
    
    # AI处理状态
    ai_processed: Mapped[bool] = mapped_column(Boolean, default=False, comment="是否已AI处理")
    ai_generated_id: Mapped[Optional[int]] = mapped_column(Integer, comment="AI生成文章ID")
    
    # 微信发布状态
    wechat_published: Mapped[bool] = mapped_column(Boolean, default=False, comment="是否已发布到微信")
    wechat_draft_id: Mapped[Optional[str]] = mapped_column(String(100), comment="微信草稿ID")
    
    # 时间戳
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now(), comment="创建时间")
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=func.now(), onupdate=func.now(), comment="更新时间"
    )

    # 关系
    source: Mapped["NewsSource"] = relationship("NewsSource", back_populates="articles")

    __table_args__ = (
        Index("idx_news_article_url_hash", "url_hash", unique=True),
        Index("idx_news_article_title_hash", "title_hash"),
        Index("idx_news_article_status", "status"),
        Index("idx_news_article_created_at", "created_at"),
        Index("idx_news_article_ai_processed", "ai_processed"),
    )
