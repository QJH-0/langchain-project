"""博客 API 路由

提供博客文章的 CRUD、列表（分页/筛选）、热门/最新、详情、相关推荐等接口。
公开接口仅返回已发布且可见的文章。
"""

import re
import logging
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, status
from sqlalchemy import select, func, and_, or_, desc, asc, update, insert, delete
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from wxai.core.deps import get_db
from wxai.core.dependencies import get_current_user_optional
from wxai.models.content import Blog, Category, Tag, blog_tags
from wxai.models.user import User
from wxai.schemas.content import (
    BlogCreate,
    BlogUpdate,
    BlogStatusUpdate,
    BlogResponse,
    BlogListResponse,
    BlogListItem,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/blogs", tags=["Blogs"])


# ==================== 工具函数 ====================


def _slugify(text: str) -> str:
    """将文本转为 URL 友好的 slug"""
    # 中文保留，英文转小写，空格转连字符
    slug = re.sub(r'[^\w\s-]', '', text.lower()).strip()
    slug = re.sub(r'[\s_]+', '-', slug)
    return slug or f"blog-{int(datetime.utcnow().timestamp())}"


def _calc_reading_time(content: str) -> int:
    """计算阅读时间（分钟），中文 300 字/分钟，英文 200 词/分钟"""
    chinese_chars = len(re.findall(r'[\u4e00-\u9fff]', content))
    english_words = len(re.findall(r'[a-zA-Z]+', content))
    total_minutes = (chinese_chars / 300) + (english_words / 200)
    return max(1, int(total_minutes) + (1 if total_minutes % 1 > 0 else 0))


async def _get_or_create_tags(db: AsyncSession, tag_names: list[str]) -> list[Tag]:
    """获取或创建标签"""
    tags = []
    for name in tag_names:
        result = await db.execute(select(Tag).where(Tag.name == name))
        tag = result.scalar_one_or_none()
        if not tag:
            tag = Tag(name=name, slug=_slugify(name))
            db.add(tag)
            await db.flush()
        tags.append(tag)
    return tags


def _blog_to_list_item(blog: Blog) -> BlogListItem:
    """将 Blog ORM 对象转换为列表项"""
    return BlogListItem(
        id=blog.id,
        title=blog.title,
        slug=blog.slug,
        summary=blog.summary,
        category_id=blog.category_id,
        category_name=blog.category.name if blog.category else None,
        tags=[t.name for t in blog.tags] if blog.tags else [],
        cover_url=blog.cover_url,
        status=blog.status,
        view_count=blog.view_count,
        reading_time=blog.reading_time,
        published_at=blog.published_at,
        created_at=blog.created_at,
        updated_at=blog.updated_at,
    )


def _blog_to_response(blog: Blog) -> BlogResponse:
    """将 Blog ORM 对象转换为响应模型"""
    return BlogResponse(
        id=blog.id,
        title=blog.title,
        slug=blog.slug,
        summary=blog.summary,
        content=blog.content,
        category_id=blog.category_id,
        category_name=blog.category.name if blog.category else None,
        tags=[t.name for t in blog.tags] if blog.tags else [],
        cover_url=blog.cover_url,
        status=blog.status,
        visible=blog.visible,
        view_count=blog.view_count,
        reading_time=blog.reading_time,
        seo_title=blog.seo_title,
        seo_description=blog.seo_description,
        published_at=blog.published_at,
        created_by=blog.created_by,
        created_at=blog.created_at,
        updated_at=blog.updated_at,
    )


# ==================== 公开接口 ====================


@router.get("", response_model=BlogListResponse)
async def list_blogs(
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100),
    category_id: Optional[int] = None,
    tag: Optional[str] = None,
    status: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
):
    """获取博客列表（公开接口，默认仅返回已发布文章）"""
    # 构建基础查询条件
    conditions = [
        Blog.is_deleted == False,
    ]

    # 公开接口默认只看已发布；status=all 返回所有状态（管理后台用）
    effective_status = status or "published"
    if effective_status != "all":
        conditions.append(Blog.status == effective_status)
        # 公开接口仅返回可见文章（管理后台 status=all 时不限制 visible）
        conditions.append(Blog.visible == True)

    if category_id is not None:
        conditions.append(Blog.category_id == category_id)

    # 构建查询
    query = (
        select(Blog)
        .options(selectinload(Blog.category), selectinload(Blog.tags))
        .where(and_(*conditions))
    )

    # 标签筛选
    if tag:
        tag_subquery = select(blog_tags.c.blog_id).join(
            Tag, Tag.id == blog_tags.c.tag_id
        ).where(Tag.name == tag)
        query = query.where(Blog.id.in_(tag_subquery))

    # 排序
    if effective_status == "published":
        query = query.order_by(desc(Blog.published_at))
    else:
        query = query.order_by(desc(Blog.created_at))

    # 总数
    count_query = select(func.count()).select_from(Blog).where(and_(*conditions))
    if tag:
        count_query = count_query.where(Blog.id.in_(tag_subquery))

    total_result = await db.execute(count_query)
    total = total_result.scalar() or 0

    # 分页
    query = query.offset((page - 1) * page_size).limit(page_size)
    result = await db.execute(query)
    blogs = result.scalars().all()

    return BlogListResponse(
        items=[_blog_to_list_item(b) for b in blogs],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/popular", response_model=list[BlogListItem])
async def get_popular_blogs(
    limit: int = Query(5, ge=1, le=50),
    db: AsyncSession = Depends(get_db),
):
    """获取热门博客（按浏览量排序）"""
    query = (
        select(Blog)
        .options(selectinload(Blog.category), selectinload(Blog.tags))
        .where(
            and_(
                Blog.is_deleted == False,
                Blog.visible == True,
                Blog.status == "published",
            )
        )
        .order_by(desc(Blog.view_count))
        .limit(limit)
    )
    result = await db.execute(query)
    blogs = result.scalars().all()
    return [_blog_to_list_item(b) for b in blogs]


@router.get("/latest", response_model=list[BlogListItem])
async def get_latest_blogs(
    limit: int = Query(5, ge=1, le=50),
    db: AsyncSession = Depends(get_db),
):
    """获取最新博客（按发布时间排序）"""
    query = (
        select(Blog)
        .options(selectinload(Blog.category), selectinload(Blog.tags))
        .where(
            and_(
                Blog.is_deleted == False,
                Blog.visible == True,
                Blog.status == "published",
            )
        )
        .order_by(desc(Blog.published_at))
        .limit(limit)
    )
    result = await db.execute(query)
    blogs = result.scalars().all()
    return [_blog_to_list_item(b) for b in blogs]


async def _increment_view_count(blog_id: int):
    """后台任务：增加博客浏览量（使用独立 session 避免属性过期）"""
    from wxai.db.session import async_session
    async with async_session() as session:
        await session.execute(
            update(Blog).where(Blog.id == blog_id).values(view_count=Blog.view_count + 1)
        )
        await session.commit()


@router.get("/{slug}", response_model=BlogResponse)
async def get_blog_detail(
    slug: str,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
):
    """获取博客详情（自动增加浏览量）"""
    query = (
        select(Blog)
        .options(selectinload(Blog.category), selectinload(Blog.tags))
        .where(
            and_(
                Blog.slug == slug,
                Blog.is_deleted == False,
            )
        )
    )
    result = await db.execute(query)
    blog = result.scalar_one_or_none()

    if not blog:
        raise HTTPException(status_code=404, detail="博客不存在")

    # 仅已发布或可见的文章对公开访问开放
    if blog.status != "published" or not blog.visible:
        raise HTTPException(status_code=404, detail="博客不存在")

    # 使用后台任务增加浏览量，避免阻塞响应
    background_tasks.add_task(_increment_view_count, blog.id)

    return _blog_to_response(blog)


@router.get("/{blog_id}/related", response_model=list[BlogListItem])
async def get_related_blogs(
    blog_id: int,
    limit: int = Query(3, ge=1, le=20),
    db: AsyncSession = Depends(get_db),
):
    """获取相关博客（基于标签相似度）"""
    # 获取当前博客的标签
    blog_result = await db.execute(
        select(Blog).options(selectinload(Blog.tags)).where(Blog.id == blog_id)
    )
    blog = blog_result.scalar_one_or_none()
    if not blog or not blog.tags:
        return []

    tag_ids = [t.id for t in blog.tags]

    # 查找共享标签的其他博客
    related_query = (
        select(Blog)
        .options(selectinload(Blog.category), selectinload(Blog.tags))
        .join(blog_tags, Blog.id == blog_tags.c.blog_id)
        .where(
            and_(
                Blog.id != blog_id,
                Blog.is_deleted == False,
                Blog.visible == True,
                Blog.status == "published",
                blog_tags.c.tag_id.in_(tag_ids),
            )
        )
        .group_by(Blog.id)
        .order_by(desc(func.count(blog_tags.c.tag_id)))
        .limit(limit)
    )
    result = await db.execute(related_query)
    blogs = result.scalars().unique().all()
    return [_blog_to_list_item(b) for b in blogs]


# ==================== 管理接口（需要认证） ====================


@router.post("", response_model=BlogResponse, status_code=status.HTTP_201_CREATED)
async def create_blog(
    blog_data: BlogCreate,
    db: AsyncSession = Depends(get_db),
    current_user: Optional[dict] = Depends(get_current_user_optional),
):
    """创建博客（需要认证）"""
    if current_user is None:
        raise HTTPException(status_code=401, detail="未认证")

    # 检查 slug 唯一性
    existing = await db.execute(select(Blog).where(Blog.slug == blog_data.slug))
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="slug 已存在")

    # 创建博客
    blog = Blog(
        title=blog_data.title,
        slug=blog_data.slug,
        summary=blog_data.summary,
        content=blog_data.content,
        category_id=blog_data.category_id,
        cover_url=blog_data.cover_url,
        seo_title=blog_data.seo_title,
        seo_description=blog_data.seo_description,
        seo_keywords=blog_data.seo_keywords,
        status=blog_data.status,
        visible=blog_data.visible,
        reading_time=_calc_reading_time(blog_data.content),
        created_by=int(current_user.get("sub", 0)) if current_user else None,
        published_at=datetime.utcnow() if blog_data.status == "published" else None,
    )
    db.add(blog)
    await db.flush()

    # flush 后保存 blog.id（autoincrement 由 RETURNING 返回，可安全访问）
    blog_id = blog.id

    # 处理标签（直接操作关联表，避免异步懒加载错误）
    if blog_data.tags:
        tags = await _get_or_create_tags(db, blog_data.tags)
        await db.execute(
            blog_tags.insert().values([
                {"blog_id": blog_id, "tag_id": tag.id} for tag in tags
            ])
        )

    await db.commit()

    # 直接构建响应（flush 后 created_at/updated_at 因 server-side default 过期，
    # 异步模式下访问会触发 MissingGreenlet，使用 datetime.utcnow() 替代）
    category_name = None
    if blog.category_id:
        cat_result = await db.execute(select(Category.name).where(Category.id == blog.category_id))
        category_name = cat_result.scalar_one_or_none()

    now = datetime.utcnow()
    return BlogResponse(
        id=blog_id,
        title=blog_data.title,
        slug=blog_data.slug,
        summary=blog_data.summary,
        content=blog_data.content,
        category_id=blog_data.category_id,
        category_name=category_name,
        tags=blog_data.tags,
        cover_url=blog_data.cover_url,
        status=blog_data.status,
        visible=blog_data.visible,
        view_count=0,
        reading_time=_calc_reading_time(blog_data.content),
        seo_title=blog_data.seo_title,
        seo_description=blog_data.seo_description,
        published_at=blog.published_at,
        created_by=int(current_user.get("sub", 0)) if current_user else None,
        created_at=now,
        updated_at=now,
    )


@router.put("/{blog_id}", response_model=BlogResponse)
async def update_blog(
    blog_id: int,
    blog_data: BlogUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: Optional[dict] = Depends(get_current_user_optional),
):
    """更新博客（需要认证）"""
    if current_user is None:
        raise HTTPException(status_code=401, detail="未认证")

    result = await db.execute(
        select(Blog)
        .options(selectinload(Blog.category), selectinload(Blog.tags))
        .where(Blog.id == blog_id)
    )
    blog = result.scalar_one_or_none()
    if not blog:
        raise HTTPException(status_code=404, detail="博客不存在")

    # 更新字段
    update_data = blog_data.model_dump(exclude_unset=True)
    tags_to_update = update_data.pop("tags", None)

    for key, value in update_data.items():
        setattr(blog, key, value)

    # 重新计算阅读时间
    if blog_data.content:
        blog.reading_time = _calc_reading_time(blog_data.content)

    # 如果状态变为 published 且没有 published_at，设置它
    if blog_data.status == "published" and not blog.published_at:
        blog.published_at = datetime.utcnow()

    # 在 flush 前保存响应数据（flush 后 onupdate=func.now() 列会过期，
    # 异步模式下访问过期属性会触发同步 IO 导致 MissingGreenlet）
    resp_data = {
        "id": blog.id,
        "title": blog.title,
        "slug": blog.slug,
        "summary": blog.summary,
        "content": blog.content,
        "category_id": blog.category_id,
        "category_name": blog.category.name if blog.category else None,
        "tags": tags_to_update if tags_to_update is not None else [t.name for t in blog.tags],
        "cover_url": blog.cover_url,
        "status": blog.status,
        "visible": blog.visible,
        "view_count": blog.view_count,
        "reading_time": blog.reading_time,
        "seo_title": blog.seo_title,
        "seo_description": blog.seo_description,
        "published_at": blog.published_at,
        "created_by": blog.created_by,
        "created_at": blog.created_at,
        "updated_at": datetime.utcnow(),
    }

    # 处理标签（直接操作关联表，避免异步懒加载错误）
    if tags_to_update is not None:
        tags = await _get_or_create_tags(db, tags_to_update)
        # 先清除旧标签关联
        await db.execute(
            blog_tags.delete().where(blog_tags.c.blog_id == blog.id)
        )
        # 插入新标签关联
        if tags:
            await db.execute(
                blog_tags.insert().values([
                    {"blog_id": blog.id, "tag_id": tag.id} for tag in tags
                ])
            )

    await db.commit()

    return BlogResponse(**resp_data)


@router.delete("/{blog_id}")
async def delete_blog(
    blog_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: Optional[dict] = Depends(get_current_user_optional),
):
    """删除博客（软删除，需要认证）"""
    if current_user is None:
        raise HTTPException(status_code=401, detail="未认证")

    result = await db.execute(select(Blog).where(Blog.id == blog_id))
    blog = result.scalar_one_or_none()
    if not blog:
        raise HTTPException(status_code=404, detail="博客不存在")

    blog.is_deleted = True
    await db.commit()
    return {"message": "已删除"}


@router.patch("/{blog_id}/status", response_model=BlogResponse)
async def update_blog_status(
    blog_id: int,
    status_data: BlogStatusUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: Optional[dict] = Depends(get_current_user_optional),
):
    """修改博客状态（需要认证）"""
    if current_user is None:
        raise HTTPException(status_code=401, detail="未认证")

    result = await db.execute(
        select(Blog)
        .options(selectinload(Blog.category), selectinload(Blog.tags))
        .where(Blog.id == blog_id)
    )
    blog = result.scalar_one_or_none()
    if not blog:
        raise HTTPException(status_code=404, detail="博客不存在")

    blog.status = status_data.status
    if status_data.status == "published" and not blog.published_at:
        blog.published_at = datetime.utcnow()

    # 在 commit 前保存需要的值（commit 后访问属性可能触发同步懒加载）
    resp_data = {
        "id": blog.id,
        "title": blog.title,
        "slug": blog.slug,
        "summary": blog.summary,
        "content": blog.content,
        "category_id": blog.category_id,
        "category_name": blog.category.name if blog.category else None,
        "tags": [t.name for t in blog.tags] if blog.tags else [],
        "cover_url": blog.cover_url,
        "status": status_data.status,
        "visible": blog.visible,
        "view_count": blog.view_count,
        "reading_time": blog.reading_time,
        "seo_title": blog.seo_title,
        "seo_description": blog.seo_description,
        "published_at": blog.published_at,
        "created_by": blog.created_by,
        "created_at": blog.created_at,
        "updated_at": blog.updated_at,
    }

    await db.commit()

    return BlogResponse(**resp_data)
