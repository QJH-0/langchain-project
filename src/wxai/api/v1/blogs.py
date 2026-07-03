"""博客管理 API 端点"""

from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from wxai.core.deps import get_current_user
from wxai.db.session import get_db
from wxai.models.user import User
from wxai.schemas.blog import (
    BlogCreate,
    BlogListResponse,
    BlogPublishRequest,
    BlogResponse,
    BlogUpdate,
)
from wxai.services.blog import BlogService

router = APIRouter()


# ===== 博客文章 =====

@router.get("/search", response_model=list[BlogListResponse], tags=["Blogs"])
async def search_blogs(
    q: Annotated[str, Query(..., min_length=1, description="搜索关键词")],
    skip: Annotated[int, Query(0, ge=0)] = 0,
    limit: Annotated[int, Query(20, ge=1, le=100)] = 20,
    status: str | None = None,
    db: AsyncSession = Depends(get_db),
) -> list[BlogListResponse]:
    """全文搜索博客"""
    blogs, _ = await BlogService.search_blogs(db, q, skip, limit, status)
    return blogs


@router.get("", response_model=list[BlogListResponse], tags=["Blogs"])
async def get_blogs(
    skip: Annotated[int, Query(0, ge=0)] = 0,
    limit: Annotated[int, Query(20, ge=1, le=100)] = 20,
    status: str | None = None,
    category_id: str | None = None,
    tag_id: str | None = None,
    author_id: str | None = None,
    db: AsyncSession = Depends(get_db),
) -> list[BlogListResponse]:
    """获取博客列表"""
    blogs, _ = await BlogService.get_blogs(db, skip, limit, status, category_id, tag_id, author_id)
    return blogs


@router.get("/{blog_id}", response_model=BlogResponse, tags=["Blogs"])
async def get_blog(
    blog_id: str,
    db: AsyncSession = Depends(get_db),
) -> BlogResponse:
    """获取博客详情"""
    return await BlogService.get_blog(db, blog_id)


@router.get("/slug/{slug}", response_model=BlogResponse, tags=["Blogs"])
async def get_blog_by_slug(
    slug: str,
    db: AsyncSession = Depends(get_db),
) -> BlogResponse:
    """通过 slug 获取博客"""
    return await BlogService.get_blog_by_slug(db, slug)


@router.post("", response_model=BlogResponse, tags=["Blogs"])
async def create_blog(
    blog_data: BlogCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> BlogResponse:
    """创建博客"""
    return await BlogService.create_blog(db, blog_data, current_user.id)


@router.put("/{blog_id}", response_model=BlogResponse, tags=["Blogs"])
async def update_blog(
    blog_id: str,
    blog_data: BlogUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> BlogResponse:
    """更新博客"""
    return await BlogService.update_blog(db, blog_id, blog_data)


@router.delete("/{blog_id}", tags=["Blogs"])
async def delete_blog(
    blog_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, str]:
    """删除博客"""
    await BlogService.delete_blog(db, blog_id)
    return {"message": "博客删除成功"}


@router.post("/{blog_id}/publish", response_model=BlogResponse, tags=["Blogs"])
async def publish_blog(
    blog_id: str,
    publish_request: BlogPublishRequest | None = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> BlogResponse:
    """发布博客"""
    publish_at = publish_request.publish_at if publish_request else None
    return await BlogService.publish_blog(db, blog_id, publish_at)


@router.post("/{blog_id}/archive", response_model=BlogResponse, tags=["Blogs"])
async def archive_blog(
    blog_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> BlogResponse:
    """归档博客"""
    return await BlogService.archive_blog(db, blog_id)


@router.post("/{blog_id}/view", tags=["Blogs"])
async def increment_view_count(
    blog_id: str,
    db: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    """增加浏览量"""
    await BlogService.increment_view_count(db, blog_id)
    return {"message": "浏览量增加成功"}
