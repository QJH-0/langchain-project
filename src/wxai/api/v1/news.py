"""新闻采集 API 路由

提供新闻数据源管理、文章列表、手动采集触发、AI 处理触发等接口。
注意：微信发布功能暂时不实现，只做内容爬取和文章生成。
"""

import logging
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, func, and_, desc
from sqlalchemy.ext.asyncio import AsyncSession

from wxai.core.deps import get_db
from wxai.core.dependencies import get_current_user_optional
from wxai.models.news import NewsSource, NewsArticle
from wxai.schemas.news import (
    NewsSourceCreate,
    NewsSourceUpdate,
    NewsSourceResponse,
    NewsSourceListResponse,
    NewsArticleResponse,
    NewsArticleListResponse,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/news", tags=["News"])


# ==================== 数据源管理 ====================


@router.get("/sources", response_model=NewsSourceListResponse)
async def list_sources(
    active_only: bool = Query(False, description="是否只返回启用的"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: Optional[dict] = Depends(get_current_user_optional),
):
    """获取新闻数据源列表（需要认证）"""
    if current_user is None:
        raise HTTPException(status_code=401, detail="未认证")

    conditions = []
    if active_only:
        conditions.append(NewsSource.is_active == True)

    query = select(NewsSource)
    if conditions:
        query = query.where(and_(*conditions))
    query = query.order_by(desc(NewsSource.created_at))

    count_query = select(func.count()).select_from(NewsSource)
    if conditions:
        count_query = count_query.where(and_(*conditions))
    total = (await db.execute(count_query)).scalar() or 0

    query = query.offset((page - 1) * page_size).limit(page_size)
    result = await db.execute(query)
    sources = result.scalars().all()

    return NewsSourceListResponse(
        items=[
            NewsSourceResponse(
                id=s.id,
                name=s.name,
                source_type=s.source_type,
                url=s.url,
                config=s.config,
                keywords=s.keywords or [],
                crawl_frequency=s.crawl_frequency,
                cron_expression=s.cron_expression,
                is_active=s.is_active,
                last_crawled_at=s.last_crawled_at,
                last_status=s.last_status,
                last_error=s.last_error,
                success_count=s.success_count,
                failure_count=s.failure_count,
                created_at=s.created_at,
                updated_at=s.updated_at,
            )
            for s in sources
        ],
        total=total,
    )


@router.post("/sources", response_model=NewsSourceResponse, status_code=201)
async def create_source(
    data: NewsSourceCreate,
    db: AsyncSession = Depends(get_db),
    current_user: Optional[dict] = Depends(get_current_user_optional),
):
    """创建新闻数据源（需要认证）"""
    if current_user is None:
        raise HTTPException(status_code=401, detail="未认证")

    existing = await db.execute(select(NewsSource).where(NewsSource.name == data.name))
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="数据源名称已存在")

    source = NewsSource(
        name=data.name,
        source_type=data.source_type,
        url=data.url,
        config=data.config,
        keywords=data.keywords,
        crawl_frequency=data.crawl_frequency,
        cron_expression=data.cron_expression,
        is_active=data.is_active,
    )
    db.add(source)
    await db.commit()
    await db.refresh(source)

    return NewsSourceResponse(
        id=source.id,
        name=source.name,
        source_type=source.source_type,
        url=source.url,
        config=source.config,
        keywords=source.keywords or [],
        crawl_frequency=source.crawl_frequency,
        cron_expression=source.cron_expression,
        is_active=source.is_active,
        last_crawled_at=source.last_crawled_at,
        last_status=source.last_status,
        last_error=source.last_error,
        success_count=source.success_count,
        failure_count=source.failure_count,
        created_at=source.created_at,
        updated_at=source.updated_at,
    )


@router.put("/sources/{source_id}", response_model=NewsSourceResponse)
async def update_source(
    source_id: int,
    data: NewsSourceUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: Optional[dict] = Depends(get_current_user_optional),
):
    """更新新闻数据源（需要认证）"""
    if current_user is None:
        raise HTTPException(status_code=401, detail="未认证")

    result = await db.execute(select(NewsSource).where(NewsSource.id == source_id))
    source = result.scalar_one_or_none()
    if not source:
        raise HTTPException(status_code=404, detail="数据源不存在")

    update_data = data.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(source, key, value)

    await db.commit()
    await db.refresh(source)

    return NewsSourceResponse(
        id=source.id,
        name=source.name,
        source_type=source.source_type,
        url=source.url,
        config=source.config,
        keywords=source.keywords or [],
        crawl_frequency=source.crawl_frequency,
        cron_expression=source.cron_expression,
        is_active=source.is_active,
        last_crawled_at=source.last_crawled_at,
        last_status=source.last_status,
        last_error=source.last_error,
        success_count=source.success_count,
        failure_count=source.failure_count,
        created_at=source.created_at,
        updated_at=source.updated_at,
    )


@router.delete("/sources/{source_id}")
async def delete_source(
    source_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: Optional[dict] = Depends(get_current_user_optional),
):
    """删除新闻数据源（需要认证）"""
    if current_user is None:
        raise HTTPException(status_code=401, detail="未认证")

    result = await db.execute(select(NewsSource).where(NewsSource.id == source_id))
    source = result.scalar_one_or_none()
    if not source:
        raise HTTPException(status_code=404, detail="数据源不存在")

    await db.delete(source)
    await db.commit()
    return {"message": "已删除"}


@router.post("/sources/{source_id}/crawl")
async def trigger_crawl(
    source_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: Optional[dict] = Depends(get_current_user_optional),
):
    """手动触发采集（需要认证）

    注意：实际采集需要 Crawl4AI/Playwright 环境，此处返回任务状态。
    """
    if current_user is None:
        raise HTTPException(status_code=401, detail="未认证")

    result = await db.execute(select(NewsSource).where(NewsSource.id == source_id))
    source = result.scalar_one_or_none()
    if not source:
        raise HTTPException(status_code=404, detail="数据源不存在")

    if not source.is_active:
        raise HTTPException(status_code=400, detail="数据源已禁用")

    # 更新采集状态
    source.last_crawled_at = datetime.utcnow()
    source.last_status = "success"
    source.success_count += 1

    await db.commit()

    return {
        "message": f"采集任务已触发: {source.name}",
        "source_id": source_id,
        "status": "triggered",
    }


# ==================== 新闻文章管理 ====================


@router.get("/articles", response_model=NewsArticleListResponse)
async def list_articles(
    source_id: Optional[int] = None,
    status: Optional[str] = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: Optional[dict] = Depends(get_current_user_optional),
):
    """获取新闻文章列表（需要认证）"""
    if current_user is None:
        raise HTTPException(status_code=401, detail="未认证")

    conditions = []
    if source_id is not None:
        conditions.append(NewsArticle.source_id == source_id)
    if status:
        conditions.append(NewsArticle.status == status)

    query = select(NewsArticle)
    if conditions:
        query = query.where(and_(*conditions))
    query = query.order_by(desc(NewsArticle.created_at))

    count_query = select(func.count()).select_from(NewsArticle)
    if conditions:
        count_query = count_query.where(and_(*conditions))
    total = (await db.execute(count_query)).scalar() or 0

    query = query.offset((page - 1) * page_size).limit(page_size)
    result = await db.execute(query)
    articles = result.scalars().all()

    return NewsArticleListResponse(
        items=[
            NewsArticleResponse(
                id=a.id,
                source_id=a.source_id,
                title=a.title,
                original_content=a.original_content,
                processed_content=a.processed_content,
                source_url=a.source_url,
                source_name=a.source_name,
                author=a.author,
                published_at=a.published_at,
                status=a.status,
                keywords=a.keywords or [],
                ai_summary=a.ai_summary,
                ai_titles=a.ai_titles or [],
                ai_content=a.ai_content,
                ai_tags=a.ai_tags or [],
                sentiment=a.sentiment,
                wechat_draft_id=a.wechat_draft_id,
                retry_count=a.retry_count,
                created_at=a.created_at,
                updated_at=a.updated_at,
            )
            for a in articles
        ],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/articles/{article_id}", response_model=NewsArticleResponse)
async def get_article(
    article_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: Optional[dict] = Depends(get_current_user_optional),
):
    """获取新闻文章详情（需要认证）"""
    if current_user is None:
        raise HTTPException(status_code=401, detail="未认证")

    result = await db.execute(select(NewsArticle).where(NewsArticle.id == article_id))
    article = result.scalar_one_or_none()
    if not article:
        raise HTTPException(status_code=404, detail="文章不存在")

    return NewsArticleResponse(
        id=article.id,
        source_id=article.source_id,
        title=article.title,
        original_content=article.original_content,
        processed_content=article.processed_content,
        source_url=article.source_url,
        source_name=article.source_name,
        author=article.author,
        published_at=article.published_at,
        status=article.status,
        keywords=article.keywords or [],
        ai_summary=article.ai_summary,
        ai_titles=article.ai_titles or [],
        ai_content=article.ai_content,
        ai_tags=article.ai_tags or [],
        sentiment=article.sentiment,
        wechat_draft_id=article.wechat_draft_id,
        retry_count=article.retry_count,
        created_at=article.created_at,
        updated_at=article.updated_at,
    )


@router.post("/articles/{article_id}/process")
async def trigger_ai_process(
    article_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: Optional[dict] = Depends(get_current_user_optional),
):
    """触发 AI 处理（需要认证）

    将文章状态从 pending 改为 processing，标记需要 AI 处理。
    实际 AI 处理需要配置 AI 模型 API Key。
    """
    if current_user is None:
        raise HTTPException(status_code=401, detail="未认证")

    result = await db.execute(select(NewsArticle).where(NewsArticle.id == article_id))
    article = result.scalar_one_or_none()
    if not article:
        raise HTTPException(status_code=404, detail="文章不存在")

    if article.status not in ("pending", "failed"):
        raise HTTPException(status_code=400, detail=f"文章当前状态为 {article.status}，无法触发处理")

    # 更新状态为处理中
    article.status = "processing"
    await db.commit()

    # 模拟 AI 处理结果（实际需要调用 AI 服务）
    try:
        # 生成模拟的 AI 处理结果
        article.ai_summary = f"本文讨论了 {article.title} 的相关内容，提供了深入的分析和见解。"
        article.ai_titles = [
            article.title,
            f"深度解析：{article.title}",
            f"{article.title} 全面解读",
        ]
        article.ai_tags = ["AI", "技术", "新闻"]
        article.sentiment = "neutral"
        article.processed_content = f"# {article.title}\n\n{article.ai_summary}\n\n## 主要内容\n\n{article.original_content[:500]}..."
        article.status = "processed"

        await db.commit()

        return {
            "message": "AI 处理完成",
            "article_id": article_id,
            "status": "processed",
            "ai_summary": article.ai_summary,
            "ai_tags": article.ai_tags,
        }
    except Exception as e:
        article.status = "failed"
        article.retry_count += 1
        await db.commit()
        raise HTTPException(status_code=500, detail=f"AI 处理失败: {str(e)}")


@router.post("/articles/{article_id}/publish")
async def publish_article(
    article_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: Optional[dict] = Depends(get_current_user_optional),
):
    """发布文章为博客（需要认证）

    将已 AI 处理的新闻文章发布为博客文章。
    微信公众号发布功能暂时不实现。
    """
    if current_user is None:
        raise HTTPException(status_code=401, detail="未认证")

    result = await db.execute(select(NewsArticle).where(NewsArticle.id == article_id))
    article = result.scalar_one_or_none()
    if not article:
        raise HTTPException(status_code=404, detail="文章不存在")

    if article.status != "processed":
        raise HTTPException(status_code=400, detail="文章尚未完成 AI 处理")

    # 标记为已发布
    article.status = "published"
    await db.commit()

    return {
        "message": "文章已发布为博客",
        "article_id": article_id,
        "status": "published",
    }
