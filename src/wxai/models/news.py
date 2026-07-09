"""新闻采集模型

包含新闻数据源和新闻文章模型。
"""

from datetime import datetime
from typing import Optional

from sqlalchemy import (
    String, Text, Integer, Boolean, DateTime, JSON, Float,
    ForeignKey, Index,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from wxai.db.session import Base


class NewsSource(Base):
    """新闻数据源表"""

    __tablename__ = "news_sources"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False, comment="数据源名称")

    # 采集配置
    source_type: Mapped[str] = mapped_column(
        String(20), nullable=False, comment="类型: rss/api/web"
    )
    url: Mapped[str] = mapped_column(String(2000), nullable=False, comment="数据源 URL")
    config: Mapped[Optional[dict]] = mapped_column(JSON, comment="采集配置 (选择器、请求头等)")

    # 关键词
    keywords: Mapped[list] = mapped_column(JSON, default=list, comment="监控关键词")

    # 采集频率
    crawl_frequency: Mapped[str] = mapped_column(
        String(50), default="hourly", comment="采集频率: realtime/15min/hourly/daily/custom"
    )
    cron_expression: Mapped[Optional[str]] = mapped_column(String(100), comment="自定义 cron 表达式")

    # 状态
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, index=True, comment="是否启用")

    # 采集统计
    last_crawled_at: Mapped[Optional[datetime]] = mapped_column(DateTime, comment="最后采集时间")
    last_status: Mapped[Optional[str]] = mapped_column(
        String(20), comment="最后状态: success/failed"
    )
    last_error: Mapped[Optional[str]] = mapped_column(Text, comment="最后错误信息")
    success_count: Mapped[int] = mapped_column(Integer, default=0, comment="成功采集次数")
    failure_count: Mapped[int] = mapped_column(Integer, default=0, comment="失败采集次数")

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
        {"comment": "新闻数据源表"},
    )


class NewsArticle(Base):
    """新闻文章表"""

    __tablename__ = "news_articles"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    source_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("news_sources.id", ondelete="SET NULL"), index=True, comment="数据源 ID"
    )

    # 基本信息
    title: Mapped[str] = mapped_column(String(500), nullable=False, index=True, comment="标题")
    original_content: Mapped[str] = mapped_column(Text, nullable=False, comment="原始内容 (Markdown)")
    processed_content: Mapped[Optional[str]] = mapped_column(Text, comment="AI 处理后内容")
    html_content: Mapped[Optional[str]] = mapped_column(Text, comment="HTML 内容")

    # 来源信息
    source_url: Mapped[str] = mapped_column(String(2000), nullable=False, index=True, comment="来源 URL")
    source_name: Mapped[Optional[str]] = mapped_column(String(100), index=True, comment="来源名称")
    author: Mapped[Optional[str]] = mapped_column(String(200), comment="作者")
    published_at: Mapped[Optional[datetime]] = mapped_column(DateTime, index=True, comment="原文发布时间")

    # 状态
    status: Mapped[str] = mapped_column(
        String(20), default="pending", index=True,
        comment="状态: pending/processing/processed/published/failed"
    )

    # AI 处理结果
    keywords: Mapped[list] = mapped_column(JSON, default=list, comment="关键词列表")
    ai_summary: Mapped[Optional[str]] = mapped_column(Text, comment="AI 摘要")
    ai_titles: Mapped[list] = mapped_column(JSON, default=list, comment="AI 生成标题候选")
    ai_content: Mapped[Optional[dict]] = mapped_column(JSON, comment="结构化 AI 输出")
    ai_tags: Mapped[list] = mapped_column(JSON, default=list, comment="AI 标签")
    sentiment: Mapped[Optional[str]] = mapped_column(
        String(20), comment="情感: positive/neutral/negative"
    )

    # 微信发布
    wechat_draft_id: Mapped[Optional[str]] = mapped_column(String(100), comment="微信草稿 ID")
    wechat_media_id: Mapped[Optional[str]] = mapped_column(String(100), comment="微信素材 ID")

    # 重试和工作流
    retry_count: Mapped[int] = mapped_column(Integer, default=0, comment="重试次数")
    workflow_state: Mapped[dict] = mapped_column(JSON, default=dict, comment="LangGraph 工作流状态")

    # 元数据（Python 属性名为 extra_metadata，数据库列名为 metadata）
    extra_metadata: Mapped[dict] = mapped_column("metadata", JSON, default=dict, comment="元数据")

    # 时间戳
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now(), comment="创建时间")
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=func.now(), onupdate=func.now(), comment="更新时间"
    )

    # 关系
    source: Mapped[Optional["NewsSource"]] = relationship("NewsSource", back_populates="articles")

    __table_args__ = (
        Index("idx_news_article_status", "status"),
        Index("idx_news_article_source_url", "source_url"),
        Index("idx_news_article_published_at", "published_at"),
        {"comment": "新闻文章表"},
    )
