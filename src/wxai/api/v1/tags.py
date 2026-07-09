"""标签管理 API 路由

提供标签的 CRUD 操作。
"""

import logging
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, func, desc
from sqlalchemy.ext.asyncio import AsyncSession

from wxai.core.deps import get_db
from wxai.core.dependencies import get_current_user_optional
from wxai.models.content import Tag, blog_tags, Blog
from wxai.schemas.content import (
    TagCreate,
    TagResponse,
    TagListResponse,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/tags", tags=["Tags"])


@router.get("", response_model=TagListResponse)
async def list_tags(
    sort: str = Query("name", description="排序方式: name / count"),
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
):
    """获取标签列表（公开接口）"""
    if sort == "count":
        # 按使用次数排序
        query = (
            select(Tag, func.count(blog_tags.c.blog_id).label("blog_count"))
            .outerjoin(blog_tags, Tag.id == blog_tags.c.tag_id)
            .group_by(Tag.id)
            .order_by(desc("blog_count"))
        )
    else:
        query = select(Tag).order_by(Tag.name)

    # 总数
    count_result = await db.execute(select(func.count()).select_from(Tag))
    total = count_result.scalar() or 0

    # 分页
    if sort == "count":
        query = query.offset((page - 1) * page_size).limit(page_size)
        result = await db.execute(query)
        rows = result.all()
        tags = [
            TagResponse(
                id=row[0].id,
                name=row[0].name,
                slug=row[0].slug,
                created_at=row[0].created_at,
            )
            for row in rows
        ]
    else:
        query = query.offset((page - 1) * page_size).limit(page_size)
        result = await db.execute(query)
        tags = [
            TagResponse(
                id=t.id,
                name=t.name,
                slug=t.slug,
                created_at=t.created_at,
            )
            for t in result.scalars().all()
        ]

    return TagListResponse(items=tags, total=total)


@router.get("/popular", response_model=list[TagResponse])
async def get_popular_tags(
    limit: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    """获取热门标签（按使用次数排序）"""
    query = (
        select(Tag, func.count(blog_tags.c.blog_id).label("blog_count"))
        .join(blog_tags, Tag.id == blog_tags.c.tag_id)
        .join(Blog, Blog.id == blog_tags.c.blog_id)
        .where(Blog.is_deleted == False)
        .group_by(Tag.id)
        .order_by(desc("blog_count"))
        .limit(limit)
    )
    result = await db.execute(query)
    rows = result.all()

    return [
        TagResponse(
            id=row[0].id,
            name=row[0].name,
            slug=row[0].slug,
            created_at=row[0].created_at,
        )
        for row in rows
    ]


@router.post("", response_model=TagResponse, status_code=201)
async def create_tag(
    data: TagCreate,
    db: AsyncSession = Depends(get_db),
    current_user: Optional[dict] = Depends(get_current_user_optional),
):
    """创建标签（需要认证）"""
    if current_user is None:
        raise HTTPException(status_code=401, detail="未认证")

    # 检查名称唯一性
    existing = await db.execute(select(Tag).where(Tag.name == data.name))
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="标签名称已存在")

    tag = Tag(name=data.name, slug=data.slug)
    db.add(tag)
    await db.commit()
    await db.refresh(tag)

    return TagResponse(
        id=tag.id,
        name=tag.name,
        slug=tag.slug,
        created_at=tag.created_at,
    )


@router.delete("/{tag_id}")
async def delete_tag(
    tag_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: Optional[dict] = Depends(get_current_user_optional),
):
    """删除标签（需要认证）"""
    if current_user is None:
        raise HTTPException(status_code=401, detail="未认证")

    result = await db.execute(select(Tag).where(Tag.id == tag_id))
    tag = result.scalar_one_or_none()
    if not tag:
        raise HTTPException(status_code=404, detail="标签不存在")

    await db.delete(tag)
    await db.commit()
    return {"message": "已删除"}
