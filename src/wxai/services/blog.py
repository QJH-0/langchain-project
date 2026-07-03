"""博客管理服务"""

from datetime import datetime
from typing import Any

from fastapi import HTTPException, status
from sqlalchemy import select, and_, or_, func, text
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from wxai.models.blog import Blog, Category, Tag
from wxai.schemas.blog import (
    BlogCreate,
    BlogListResponse,
    BlogResponse,
    BlogUpdate,
    CategoryCreate,
    CategoryResponse,
    CategoryUpdate,
    TagCreate,
    TagResponse,
    TagUpdate,
)


class BlogService:
    """博客管理服务"""

    @staticmethod
    async def search_blogs(
        db: AsyncSession,
        search_query: str,
        skip: int = 0,
        limit: int = 20,
        status: str | None = None,
    ) -> tuple[list[BlogListResponse], int]:
        """全文搜索博客"""
        # 使用 PostgreSQL 全文搜索
        search_vector = func.to_tsvector('simple', Blog.title + ' ' + Blog.content + ' ' + Blog.excerpt)
        search_query_ts = func.plainto_tsquery('simple', search_query)
        
        query = select(Blog).options(selectinload(Blog.categories), selectinload(Blog.tags))
        
        # 全文搜索条件
        conditions = [search_vector.op('@@')(search_query_ts)]
        
        # 状态筛选
        if status:
            conditions.append(Blog.status == status)
        
        # 软删除过滤
        conditions.append(Blog.deleted_at.is_(None))
        
        query = query.where(and_(*conditions))

        # 获取总数
        count_query = select(func.count(Blog.id)).where(and_(*conditions))
        count_result = await db.execute(count_query)
        total = count_result.scalar()

        # 按相关性排序
        query = query.order_by(func.ts_rank(search_vector, search_query_ts).desc())
        query = query.offset(skip).limit(limit)
        result = await db.execute(query)
        blogs = result.scalars().all()

        return [BlogListResponse.model_validate(blog) for blog in blogs], total

    @staticmethod
    async def get_blogs(
        db: AsyncSession,
        skip: int = 0,
        limit: int = 20,
        status: str | None = None,
        category_id: str | None = None,
        tag_id: str | None = None,
        author_id: str | None = None,
    ) -> tuple[list[BlogListResponse], int]:
        """获取博客列表"""
        query = select(Blog).options(selectinload(Blog.categories), selectinload(Blog.tags))

        # 筛选条件
        conditions = []
        if status:
            conditions.append(Blog.status == status)
        if category_id:
            query = query.join(Blog.categories).where(Category.id == category_id)
        if tag_id:
            query = query.join(Blog.tags).where(Tag.id == tag_id)
        if author_id:
            conditions.append(Blog.author_id == author_id)
        
        # 软删除过滤
        conditions.append(Blog.deleted_at.is_(None))
        
        if conditions:
            query = query.where(and_(*conditions))

        # 获取总数
        count_query = select(Blog.id)
        if conditions:
            count_query = count_query.where(and_(*conditions))
        if category_id:
            count_query = count_query.join(Blog.categories).where(Category.id == category_id)
        if tag_id:
            count_query = count_query.join(Blog.tags).where(Tag.id == tag_id)
        
        count_result = await db.execute(count_query)
        total = len(count_result.all())

        # 分页
        query = query.order_by(Blog.created_at.desc()).offset(skip).limit(limit)
        result = await db.execute(query)
        blogs = result.scalars().all()

        return [BlogListResponse.model_validate(blog) for blog in blogs], total

    @staticmethod
    async def get_blog(db: AsyncSession, blog_id: str) -> BlogResponse:
        """获取博客详情"""
        result = await db.execute(
            select(Blog)
            .options(selectinload(Blog.categories), selectinload(Blog.tags))
            .where(Blog.id == blog_id, Blog.deleted_at.is_(None))
        )
        blog = result.scalar_one_or_none()

        if not blog:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="博客不存在",
            )

        return BlogResponse.model_validate(blog)

    @staticmethod
    async def get_blog_by_slug(db: AsyncSession, slug: str) -> BlogResponse:
        """通过 slug 获取博客"""
        result = await db.execute(
            select(Blog)
            .options(selectinload(Blog.categories), selectinload(Blog.tags))
            .where(Blog.slug == slug, Blog.deleted_at.is_(None))
        )
        blog = result.scalar_one_or_none()

        if not blog:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="博客不存在",
            )

        return BlogResponse.model_validate(blog)

    @staticmethod
    async def create_blog(db: AsyncSession, blog_data: BlogCreate, author_id: str) -> BlogResponse:
        """创建博客"""
        # 检查 slug 是否已存在
        result = await db.execute(select(Blog).where(Blog.slug == blog_data.slug))
        if result.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Slug 已存在",
            )

        # 创建博客
        blog = Blog(
            title=blog_data.title,
            slug=blog_data.slug,
            content=blog_data.content,
            excerpt=blog_data.excerpt,
            cover_url=blog_data.cover_url,
            author_id=author_id,
            status="draft",
            meta_title=blog_data.meta_title,
            meta_description=blog_data.meta_description,
            meta_keywords=blog_data.meta_keywords,
        )
        
        # 计算阅读时间
        blog.reading_time = blog.calculate_reading_time()

        db.add(blog)
        await db.flush()  # 获取 blog.id

        # 关联分类
        if blog_data.category_ids:
            result = await db.execute(
                select(Category).where(Category.id.in_(blog_data.category_ids))
            )
            categories = result.scalars().all()
            blog.categories.extend(categories)

        # 关联标签
        if blog_data.tag_ids:
            result = await db.execute(
                select(Tag).where(Tag.id.in_(blog_data.tag_ids))
            )
            tags = result.scalars().all()
            blog.tags.extend(tags)

        await db.commit()
        await db.refresh(blog, ["categories", "tags"])

        return BlogResponse.model_validate(blog)

    @staticmethod
    async def update_blog(db: AsyncSession, blog_id: str, blog_data: BlogUpdate) -> BlogResponse:
        """更新博客"""
        result = await db.execute(
            select(Blog)
            .options(selectinload(Blog.categories), selectinload(Blog.tags))
            .where(Blog.id == blog_id, Blog.deleted_at.is_(None))
        )
        blog = result.scalar_one_or_none()

        if not blog:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="博客不存在",
            )

        # 更新字段
        update_data = blog_data.model_dump(exclude_unset=True, exclude={"category_ids", "tag_ids"})
        for field, value in update_data.items():
            setattr(blog, field, value)

        # 如果内容变更，重新计算阅读时间
        if "content" in update_data:
            blog.reading_time = blog.calculate_reading_time()

        # 更新分类
        if blog_data.category_ids is not None:
            result = await db.execute(
                select(Category).where(Category.id.in_(blog_data.category_ids))
            )
            categories = result.scalars().all()
            blog.categories.clear()
            blog.categories.extend(categories)

        # 更新标签
        if blog_data.tag_ids is not None:
            result = await db.execute(
                select(Tag).where(Tag.id.in_(blog_data.tag_ids))
            )
            tags = result.scalars().all()
            blog.tags.clear()
            blog.tags.extend(tags)

        await db.commit()
        await db.refresh(blog, ["categories", "tags"])

        return BlogResponse.model_validate(blog)

    @staticmethod
    async def delete_blog(db: AsyncSession, blog_id: str) -> None:
        """软删除博客"""
        result = await db.execute(select(Blog).where(Blog.id == blog_id, Blog.deleted_at.is_(None)))
        blog = result.scalar_one_or_none()

        if not blog:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="博客不存在",
            )

        blog.deleted_at = datetime.now()
        await db.commit()

    @staticmethod
    async def publish_blog(db: AsyncSession, blog_id: str, publish_at: datetime | None = None) -> BlogResponse:
        """发布博客"""
        result = await db.execute(
            select(Blog)
            .options(selectinload(Blog.categories), selectinload(Blog.tags))
            .where(Blog.id == blog_id, Blog.deleted_at.is_(None))
        )
        blog = result.scalar_one_or_none()

        if not blog:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="博客不存在",
            )

        blog.status = "published"
        blog.published_at = publish_at or datetime.now()

        await db.commit()
        await db.refresh(blog, ["categories", "tags"])

        return BlogResponse.model_validate(blog)

    @staticmethod
    async def archive_blog(db: AsyncSession, blog_id: str) -> BlogResponse:
        """归档博客"""
        result = await db.execute(
            select(Blog)
            .options(selectinload(Blog.categories), selectinload(Blog.tags))
            .where(Blog.id == blog_id, Blog.deleted_at.is_(None))
        )
        blog = result.scalar_one_or_none()

        if not blog:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="博客不存在",
            )

        blog.status = "archived"

        await db.commit()
        await db.refresh(blog, ["categories", "tags"])

        return BlogResponse.model_validate(blog)

    @staticmethod
    async def increment_view_count(db: AsyncSession, blog_id: str) -> None:
        """增加浏览量"""
        result = await db.execute(select(Blog).where(Blog.id == blog_id, Blog.deleted_at.is_(None)))
        blog = result.scalar_one_or_none()

        if blog:
            blog.view_count += 1
            await db.commit()


class CategoryService:
    """分类管理服务"""

    @staticmethod
    async def get_categories(
        db: AsyncSession,
        skip: int = 0,
        limit: int = 100,
        is_active: bool | None = None,
    ) -> list[CategoryResponse]:
        """获取分类列表"""
        query = select(Category)

        if is_active is not None:
            query = query.where(Category.is_active == is_active)

        query = query.order_by(Category.sort_order).offset(skip).limit(limit)
        result = await db.execute(query)
        categories = result.scalars().all()

        return [CategoryResponse.model_validate(category) for category in categories]

    @staticmethod
    async def get_category(db: AsyncSession, category_id: str) -> CategoryResponse:
        """获取分类详情"""
        result = await db.execute(select(Category).where(Category.id == category_id))
        category = result.scalar_one_or_none()

        if not category:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="分类不存在",
            )

        return CategoryResponse.model_validate(category)

    @staticmethod
    async def create_category(db: AsyncSession, category_data: CategoryCreate) -> CategoryResponse:
        """创建分类"""
        # 检查 slug 是否已存在
        result = await db.execute(select(Category).where(Category.slug == category_data.slug))
        if result.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Slug 已存在",
            )

        category = Category(**category_data.model_dump())
        db.add(category)
        await db.commit()
        await db.refresh(category)

        return CategoryResponse.model_validate(category)

    @staticmethod
    async def update_category(db: AsyncSession, category_id: str, category_data: CategoryUpdate) -> CategoryResponse:
        """更新分类"""
        result = await db.execute(select(Category).where(Category.id == category_id))
        category = result.scalar_one_or_none()

        if not category:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="分类不存在",
            )

        update_data = category_data.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(category, field, value)

        await db.commit()
        await db.refresh(category)

        return CategoryResponse.model_validate(category)

    @staticmethod
    async def delete_category(db: AsyncSession, category_id: str) -> None:
        """删除分类"""
        result = await db.execute(select(Category).where(Category.id == category_id))
        category = result.scalar_one_or_none()

        if not category:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="分类不存在",
            )

        await db.delete(category)
        await db.commit()


class TagService:
    """标签管理服务"""

    @staticmethod
    async def get_tags(
        db: AsyncSession,
        skip: int = 0,
        limit: int = 100,
        is_active: bool | None = None,
    ) -> list[TagResponse]:
        """获取标签列表"""
        query = select(Tag)

        if is_active is not None:
            query = query.where(Tag.is_active == is_active)

        query = query.order_by(Tag.name).offset(skip).limit(limit)
        result = await db.execute(query)
        tags = result.scalars().all()

        return [TagResponse.model_validate(tag) for tag in tags]

    @staticmethod
    async def get_tag(db: AsyncSession, tag_id: str) -> TagResponse:
        """获取标签详情"""
        result = await db.execute(select(Tag).where(Tag.id == tag_id))
        tag = result.scalar_one_or_none()

        if not tag:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="标签不存在",
            )

        return TagResponse.model_validate(tag)

    @staticmethod
    async def create_tag(db: AsyncSession, tag_data: TagCreate) -> TagResponse:
        """创建标签"""
        # 检查 slug 是否已存在
        result = await db.execute(select(Tag).where(Tag.slug == tag_data.slug))
        if result.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Slug 已存在",
            )

        tag = Tag(**tag_data.model_dump())
        db.add(tag)
        await db.commit()
        await db.refresh(tag)

        return TagResponse.model_validate(tag)

    @staticmethod
    async def update_tag(db: AsyncSession, tag_id: str, tag_data: TagUpdate) -> TagResponse:
        """更新标签"""
        result = await db.execute(select(Tag).where(Tag.id == tag_id))
        tag = result.scalar_one_or_none()

        if not tag:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="标签不存在",
            )

        update_data = tag_data.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(tag, field, value)

        await db.commit()
        await db.refresh(tag)

        return TagResponse.model_validate(tag)

    @staticmethod
    async def delete_tag(db: AsyncSession, tag_id: str) -> None:
        """删除标签"""
        result = await db.execute(select(Tag).where(Tag.id == tag_id))
        tag = result.scalar_one_or_none()

        if not tag:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="标签不存在",
            )

        await db.delete(tag)
        await db.commit()
