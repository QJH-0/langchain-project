"""新闻采集API路由"""

from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from src.wxai.core.deps import get_db, get_current_user
from src.wxai.models.news import NewsSource, NewsArticle
from src.wxai.models.user import User
from src.wxai.schemas.news import (
    NewsSourceCreate,
    NewsSourceUpdate,
    NewsSourceResponse,
    NewsSourceStats,
    NewsArticleResponse,
    NewsArticleList,
    NewsArticleUpdate,
    CrawlTaskRequest,
    CrawlTaskResponse,
    CrawlStats,
)
from src.wxai.services.crawler import NewsCrawlerService

router = APIRouter(prefix="/news", tags=["新闻采集"])


# ==================== 数据源管理 ====================

@router.post("/sources", response_model=NewsSourceResponse, status_code=status.HTTP_201_CREATED)
async def create_news_source(
    source_data: NewsSourceCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """创建新闻数据源"""
    source = NewsSource(**source_data.model_dump())
    db.add(source)
    await db.commit()
    await db.refresh(source)
    return source


@router.get("/sources", response_model=List[NewsSourceResponse])
async def list_news_sources(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    is_active: Optional[bool] = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """获取新闻数据源列表"""
    query = select(NewsSource)
    
    if is_active is not None:
        query = query.where(NewsSource.is_active == is_active)
    
    query = query.order_by(NewsSource.priority.desc(), NewsSource.id.asc())
    query = query.offset(skip).limit(limit)
    
    result = await db.execute(query)
    sources = result.scalars().all()
    return sources


@router.get("/sources/{source_id}", response_model=NewsSourceResponse)
async def get_news_source(
    source_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """获取单个新闻数据源"""
    result = await db.execute(select(NewsSource).where(NewsSource.id == source_id))
    source = result.scalar_one_or_none()
    
    if not source:
        raise HTTPException(status_code=404, detail="数据源不存在")
    
    return source


@router.put("/sources/{source_id}", response_model=NewsSourceResponse)
async def update_news_source(
    source_id: int,
    source_data: NewsSourceUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """更新新闻数据源"""
    result = await db.execute(select(NewsSource).where(NewsSource.id == source_id))
    source = result.scalar_one_or_none()
    
    if not source:
        raise HTTPException(status_code=404, detail="数据源不存在")
    
    for field, value in source_data.model_dump(exclude_unset=True).items():
        setattr(source, field, value)
    
    await db.commit()
    await db.refresh(source)
    return source


@router.delete("/sources/{source_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_news_source(
    source_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """删除新闻数据源"""
    result = await db.execute(select(NewsSource).where(NewsSource.id == source_id))
    source = result.scalar_one_or_none()
    
    if not source:
        raise HTTPException(status_code=404, detail="数据源不存在")
    
    await db.delete(source)
    await db.commit()


@router.get("/sources/{source_id}/stats", response_model=NewsSourceStats)
async def get_news_source_stats(
    source_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """获取数据源统计信息"""
    result = await db.execute(select(NewsSource).where(NewsSource.id == source_id))
    source = result.scalar_one_or_none()
    
    if not source:
        raise HTTPException(status_code=404, detail="数据源不存在")
    
    total = source.success_count + source.failure_count
    success_rate = (source.success_count / total * 100) if total > 0 else 0.0
    
    return NewsSourceStats(
        id=source.id,
        name=source.name,
        success_count=source.success_count,
        failure_count=source.failure_count,
        success_rate=round(success_rate, 2),
        last_crawl_time=source.last_crawl_time,
        last_error=source.last_error,
    )


# ==================== 文章管理 ====================

@router.get("/articles", response_model=List[NewsArticleList])
async def list_news_articles(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    source_id: Optional[int] = None,
    status: Optional[str] = None,
    ai_processed: Optional[bool] = None,
    wechat_published: Optional[bool] = None,
    category: Optional[str] = None,
    language: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """获取新闻文章列表"""
    query = select(NewsArticle).join(NewsSource)
    
    if source_id is not None:
        query = query.where(NewsArticle.source_id == source_id)
    
    if status is not None:
        query = query.where(NewsArticle.status == status)
    
    if ai_processed is not None:
        query = query.where(NewsArticle.ai_processed == ai_processed)
    
    if wechat_published is not None:
        query = query.where(NewsArticle.wechat_published == wechat_published)
    
    if category is not None:
        query = query.where(NewsArticle.category == category)
    
    if language is not None:
        query = query.where(NewsArticle.language == language)
    
    query = query.order_by(NewsArticle.created_at.desc())
    query = query.offset(skip).limit(limit)
    
    result = await db.execute(query)
    articles = result.scalars().all()
    
    # 转换为列表格式
    article_list = []
    for article in articles:
        article_list.append(NewsArticleList(
            id=article.id,
            title=article.title,
            original_url=article.original_url,
            author=article.author,
            publish_time=article.publish_time,
            status=article.status,
            ai_processed=article.ai_processed,
            wechat_published=article.wechat_published,
            created_at=article.created_at,
            source_name=article.source.name,
        ))
    
    return article_list


@router.get("/articles/{article_id}", response_model=NewsArticleResponse)
async def get_news_article(
    article_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """获取单个新闻文章"""
    result = await db.execute(
        select(NewsArticle).where(NewsArticle.id == article_id)
    )
    article = result.scalar_one_or_none()
    
    if not article:
        raise HTTPException(status_code=404, detail="文章不存在")
    
    return article


@router.put("/articles/{article_id}", response_model=NewsArticleResponse)
async def update_news_article(
    article_id: int,
    article_data: NewsArticleUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """更新新闻文章"""
    result = await db.execute(
        select(NewsArticle).where(NewsArticle.id == article_id)
    )
    article = result.scalar_one_or_none()
    
    if not article:
        raise HTTPException(status_code=404, detail="文章不存在")
    
    for field, value in article_data.model_dump(exclude_unset=True).items():
        setattr(article, field, value)
    
    await db.commit()
    await db.refresh(article)
    return article


@router.delete("/articles/{article_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_news_article(
    article_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """删除新闻文章"""
    result = await db.execute(
        select(NewsArticle).where(NewsArticle.id == article_id)
    )
    article = result.scalar_one_or_none()
    
    if not article:
        raise HTTPException(status_code=404, detail="文章不存在")
    
    await db.delete(article)
    await db.commit()


# ==================== 采集任务 ====================

@router.post("/crawl", response_model=CrawlTaskResponse)
async def trigger_crawl(
    task_data: CrawlTaskRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """触发采集任务"""
    crawler_service = NewsCrawlerService()
    
    # 获取要采集的数据源
    if task_data.source_id:
        result = await db.execute(
            select(NewsSource).where(
                NewsSource.id == task_data.source_id,
                NewsSource.is_active == True
            )
        )
        sources = [result.scalar_one_or_none()]
    else:
        result = await db.execute(
            select(NewsSource).where(NewsSource.is_active == True)
        )
        sources = result.scalars().all()
    
    if not sources:
        raise HTTPException(status_code=400, detail="没有可用的数据源")
    
    # 执行采集
    total_articles = 0
    for source in sources:
        articles_data = await crawler_service.crawl_source(source)
        
        for article_data in articles_data:
            # 检查去重
            url_hash = crawler_service.dedup.compute_sha256(article_data["original_url"])
            existing = await db.execute(
                select(NewsArticle).where(NewsArticle.url_hash == url_hash)
            )
            if existing.scalar_one_or_none():
                continue  # 跳过重复
            
            # 处理文章
            article = await crawler_service.process_article(article_data, source)
            if article:
                db.add(article)
                total_articles += 1
        
        await db.commit()
    
    return CrawlTaskResponse(
        task_id=f"crawl_{int(datetime.utcnow().timestamp())}",
        status="completed",
        message=f"成功采集 {total_articles} 篇文章",
    )


# ==================== 统计信息 ====================

@router.get("/stats", response_model=CrawlStats)
async def get_crawl_stats(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """获取采集统计信息"""
    # 数据源统计
    total_sources_result = await db.execute(select(func.count(NewsSource.id)))
    total_sources = total_sources_result.scalar()
    
    active_sources_result = await db.execute(
        select(func.count(NewsSource.id)).where(NewsSource.is_active == True)
    )
    active_sources = active_sources_result.scalar()
    
    # 文章统计
    total_articles_result = await db.execute(select(func.count(NewsArticle.id)))
    total_articles = total_articles_result.scalar()
    
    pending_articles_result = await db.execute(
        select(func.count(NewsArticle.id)).where(NewsArticle.status == "pending")
    )
    pending_articles = pending_articles_result.scalar()
    
    processing_articles_result = await db.execute(
        select(func.count(NewsArticle.id)).where(NewsArticle.status == "processing")
    )
    processing_articles = processing_articles_result.scalar()
    
    completed_articles_result = await db.execute(
        select(func.count(NewsArticle.id)).where(NewsArticle.status == "completed")
    )
    completed_articles = completed_articles_result.scalar()
    
    failed_articles_result = await db.execute(
        select(func.count(NewsArticle.id)).where(NewsArticle.status == "failed")
    )
    failed_articles = failed_articles_result.scalar()
    
    # 成功率
    total_processed = completed_articles + failed_articles
    success_rate = (completed_articles / total_processed * 100) if total_processed > 0 else 0.0
    
    return CrawlStats(
        total_sources=total_sources,
        active_sources=active_sources,
        total_articles=total_articles,
        pending_articles=pending_articles,
        processing_articles=processing_articles,
        completed_articles=completed_articles,
        failed_articles=failed_articles,
        success_rate=round(success_rate, 2),
    )
