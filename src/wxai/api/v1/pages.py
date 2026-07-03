"""页面管理 API 端点"""

from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from wxai.core.deps import get_current_user
from wxai.db.session import get_db
from wxai.models.user import User
from wxai.schemas.page import PageCreate, PageResponse, PageUpdate
from wxai.services.page import PageService

router = APIRouter()


@router.get("", response_model=list[PageResponse], tags=["Pages"])
async def get_pages(
    skip: Annotated[int, Query(0, ge=0)] = 0,
    limit: Annotated[int, Query(100, ge=1, le=100)] = 100,
    page_type: str | None = None,
    is_published: bool | None = None,
    db: AsyncSession = Depends(get_db),
) -> list[PageResponse]:
    """获取页面列表"""
    pages, _ = await PageService.get_pages(db, skip, limit, page_type, is_published)
    return pages


@router.get("/{page_id}", response_model=PageResponse, tags=["Pages"])
async def get_page(
    page_id: str,
    db: AsyncSession = Depends(get_db),
) -> PageResponse:
    """获取页面详情"""
    return await PageService.get_page(db, page_id)


@router.get("/slug/{slug}", response_model=PageResponse, tags=["Pages"])
async def get_page_by_slug(
    slug: str,
    db: AsyncSession = Depends(get_db),
) -> PageResponse:
    """通过 slug 获取页面"""
    return await PageService.get_page_by_slug(db, slug)


@router.get("/type/{page_type}", response_model=PageResponse, tags=["Pages"])
async def get_page_by_type(
    page_type: str,
    db: AsyncSession = Depends(get_db),
) -> PageResponse:
    """通过页面类型获取页面"""
    return await PageService.get_page_by_type(db, page_type)


@router.post("", response_model=PageResponse, tags=["Pages"])
async def create_page(
    page_data: PageCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> PageResponse:
    """创建页面"""
    return await PageService.create_page(db, page_data)


@router.put("/{page_id}", response_model=PageResponse, tags=["Pages"])
async def update_page(
    page_id: str,
    page_data: PageUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> PageResponse:
    """更新页面"""
    return await PageService.update_page(db, page_id, page_data)


@router.delete("/{page_id}", tags=["Pages"])
async def delete_page(
    page_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, str]:
    """删除页面"""
    await PageService.delete_page(db, page_id)
    return {"message": "页面删除成功"}
