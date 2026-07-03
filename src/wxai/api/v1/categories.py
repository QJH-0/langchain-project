"""分类管理 API 端点"""

from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from wxai.core.deps import get_current_user
from wxai.db.session import get_db
from wxai.models.user import User
from wxai.schemas.blog import CategoryCreate, CategoryResponse, CategoryUpdate
from wxai.services.blog import CategoryService

router = APIRouter()


@router.get("", response_model=list[CategoryResponse], tags=["Categories"])
async def get_categories(
    skip: Annotated[int, Query(0, ge=0)] = 0,
    limit: Annotated[int, Query(100, ge=1, le=100)] = 100,
    is_active: bool | None = None,
    db: AsyncSession = Depends(get_db),
) -> list[CategoryResponse]:
    """获取分类列表"""
    return await CategoryService.get_categories(db, skip, limit, is_active)


@router.get("/{category_id}", response_model=CategoryResponse, tags=["Categories"])
async def get_category(
    category_id: str,
    db: AsyncSession = Depends(get_db),
) -> CategoryResponse:
    """获取分类详情"""
    return await CategoryService.get_category(db, category_id)


@router.post("", response_model=CategoryResponse, tags=["Categories"])
async def create_category(
    category_data: CategoryCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> CategoryResponse:
    """创建分类"""
    return await CategoryService.create_category(db, category_data)


@router.put("/{category_id}", response_model=CategoryResponse, tags=["Categories"])
async def update_category(
    category_id: str,
    category_data: CategoryUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> CategoryResponse:
    """更新分类"""
    return await CategoryService.update_category(db, category_id, category_data)


@router.delete("/{category_id}", tags=["Categories"])
async def delete_category(
    category_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, str]:
    """删除分类"""
    await CategoryService.delete_category(db, category_id)
    return {"message": "分类删除成功"}
