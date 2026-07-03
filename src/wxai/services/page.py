"""页面管理服务"""

from datetime import datetime
from typing import Any

from fastapi import HTTPException, status
from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession

from wxai.models.page import Page
from wxai.schemas.page import PageCreate, PageResponse, PageUpdate


class PageService:
    """页面管理服务"""

    @staticmethod
    async def get_pages(
        db: AsyncSession,
        skip: int = 0,
        limit: int = 100,
        page_type: str | None = None,
        is_published: bool | None = None,
    ) -> tuple[list[PageResponse], int]:
        """获取页面列表"""
        query = select(Page)

        # 筛选条件
        conditions = []
        if page_type:
            conditions.append(Page.page_type == page_type)
        if is_published is not None:
            conditions.append(Page.is_published == is_published)
        
        # 软删除过滤
        conditions.append(Page.deleted_at.is_(None))
        
        if conditions:
            query = query.where(and_(*conditions))

        # 获取总数
        count_query = select(Page.id)
        if conditions:
            count_query = count_query.where(and_(*conditions))
        
        count_result = await db.execute(count_query)
        total = len(count_result.all())

        # 分页
        query = query.order_by(Page.created_at.desc()).offset(skip).limit(limit)
        result = await db.execute(query)
        pages = result.scalars().all()

        return [PageResponse.model_validate(page) for page in pages], total

    @staticmethod
    async def get_page(db: AsyncSession, page_id: str) -> PageResponse:
        """获取页面详情"""
        result = await db.execute(
            select(Page).where(Page.id == page_id, Page.deleted_at.is_(None))
        )
        page = result.scalar_one_or_none()

        if not page:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="页面不存在",
            )

        return PageResponse.model_validate(page)

    @staticmethod
    async def get_page_by_slug(db: AsyncSession, slug: str) -> PageResponse:
        """通过 slug 获取页面"""
        result = await db.execute(
            select(Page).where(Page.slug == slug, Page.deleted_at.is_(None))
        )
        page = result.scalar_one_or_none()

        if not page:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="页面不存在",
            )

        return PageResponse.model_validate(page)

    @staticmethod
    async def get_page_by_type(db: AsyncSession, page_type: str) -> PageResponse:
        """通过页面类型获取页面"""
        result = await db.execute(
            select(Page).where(
                Page.page_type == page_type,
                Page.deleted_at.is_(None)
            )
        )
        page = result.scalar_one_or_none()

        if not page:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="页面不存在",
            )

        return PageResponse.model_validate(page)

    @staticmethod
    async def create_page(db: AsyncSession, page_data: PageCreate) -> PageResponse:
        """创建页面"""
        # 检查 slug 是否已存在
        result = await db.execute(select(Page).where(Page.slug == page_data.slug))
        if result.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Slug 已存在",
            )

        # 检查页面类型是否已存在（每种类型只能有一个）
        result = await db.execute(
            select(Page).where(
                Page.page_type == page_data.page_type,
                Page.deleted_at.is_(None)
            )
        )
        if result.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"页面类型 {page_data.page_type} 已存在",
            )

        page = Page(**page_data.model_dump(exclude={"is_published"}))
        
        # 如果立即发布
        if page_data.is_published:
            page.is_published = True
            page.published_at = datetime.now()

        db.add(page)
        await db.commit()
        await db.refresh(page)

        return PageResponse.model_validate(page)

    @staticmethod
    async def update_page(db: AsyncSession, page_id: str, page_data: PageUpdate) -> PageResponse:
        """更新页面"""
        result = await db.execute(
            select(Page).where(Page.id == page_id, Page.deleted_at.is_(None))
        )
        page = result.scalar_one_or_none()

        if not page:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="页面不存在",
            )

        # 更新字段
        update_data = page_data.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(page, field, value)

        # 如果从未发布变为发布，设置发布时间
        if "is_published" in update_data and update_data["is_published"] and not page.published_at:
            page.published_at = datetime.now()

        await db.commit()
        await db.refresh(page)

        return PageResponse.model_validate(page)

    @staticmethod
    async def delete_page(db: AsyncSession, page_id: str) -> None:
        """软删除页面"""
        result = await db.execute(
            select(Page).where(Page.id == page_id, Page.deleted_at.is_(None))
        )
        page = result.scalar_one_or_none()

        if not page:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="页面不存在",
            )

        page.deleted_at = datetime.now()
        await db.commit()
