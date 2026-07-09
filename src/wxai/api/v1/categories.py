"""分类管理 API 路由

提供分类的 CRUD 操作。
"""

import logging
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, func, and_
from sqlalchemy.ext.asyncio import AsyncSession

from wxai.core.deps import get_db
from wxai.core.dependencies import get_current_user_optional
from wxai.models.content import Category, Blog
from wxai.schemas.content import (
    CategoryCreate,
    CategoryUpdate,
    CategoryResponse,
    CategoryListResponse,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/categories", tags=["Categories"])


@router.get("", response_model=CategoryListResponse)
async def list_categories(
    active_only: bool = Query(False, description="是否只返回启用的分类"),
    db: AsyncSession = Depends(get_db),
):
    """获取分类列表（公开接口）"""
    query = select(Category)
    if active_only:
        query = query.where(Category.is_active == True)
    query = query.order_by(Category.sort_order, Category.id)

    result = await db.execute(query)
    categories = result.scalars().all()

    return CategoryListResponse(
        items=[
            CategoryResponse(
                id=c.id,
                name=c.name,
                slug=c.slug,
                description=c.description,
                sort_order=c.sort_order,
                is_active=c.is_active,
                created_at=c.created_at,
                updated_at=c.updated_at,
            )
            for c in categories
        ],
        total=len(categories),
    )


@router.get("/{id_or_slug}", response_model=CategoryResponse)
async def get_category(id_or_slug: str, db: AsyncSession = Depends(get_db)):
    """获取分类详情（公开接口，支持 ID 或 slug）"""
    # 尝试按 ID 查询
    if id_or_slug.isdigit():
        result = await db.execute(select(Category).where(Category.id == int(id_or_slug)))
    else:
        result = await db.execute(select(Category).where(Category.slug == id_or_slug))

    category = result.scalar_one_or_none()
    if not category:
        raise HTTPException(status_code=404, detail="分类不存在")

    return CategoryResponse(
        id=category.id,
        name=category.name,
        slug=category.slug,
        description=category.description,
        sort_order=category.sort_order,
        is_active=category.is_active,
        created_at=category.created_at,
        updated_at=category.updated_at,
    )


@router.post("", response_model=CategoryResponse, status_code=201)
async def create_category(
    data: CategoryCreate,
    db: AsyncSession = Depends(get_db),
    current_user: Optional[dict] = Depends(get_current_user_optional),
):
    """创建分类（需要认证）"""
    if current_user is None:
        raise HTTPException(status_code=401, detail="未认证")

    # 检查 slug 唯一性
    existing = await db.execute(select(Category).where(Category.slug == data.slug))
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="slug 已存在")

    category = Category(
        name=data.name,
        slug=data.slug,
        description=data.description,
        sort_order=data.sort_order,
        is_active=data.is_active,
    )
    db.add(category)
    await db.commit()
    await db.refresh(category)

    return CategoryResponse(
        id=category.id,
        name=category.name,
        slug=category.slug,
        description=category.description,
        sort_order=category.sort_order,
        is_active=category.is_active,
        created_at=category.created_at,
        updated_at=category.updated_at,
    )


@router.put("/{category_id}", response_model=CategoryResponse)
async def update_category(
    category_id: int,
    data: CategoryUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: Optional[dict] = Depends(get_current_user_optional),
):
    """更新分类（需要认证）"""
    if current_user is None:
        raise HTTPException(status_code=401, detail="未认证")

    result = await db.execute(select(Category).where(Category.id == category_id))
    category = result.scalar_one_or_none()
    if not category:
        raise HTTPException(status_code=404, detail="分类不存在")

    update_data = data.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(category, key, value)

    await db.commit()
    await db.refresh(category)

    return CategoryResponse(
        id=category.id,
        name=category.name,
        slug=category.slug,
        description=category.description,
        sort_order=category.sort_order,
        is_active=category.is_active,
        created_at=category.created_at,
        updated_at=category.updated_at,
    )


@router.delete("/{category_id}")
async def delete_category(
    category_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: Optional[dict] = Depends(get_current_user_optional),
):
    """删除分类（需要认证）"""
    if current_user is None:
        raise HTTPException(status_code=401, detail="未认证")

    result = await db.execute(select(Category).where(Category.id == category_id))
    category = result.scalar_one_or_none()
    if not category:
        raise HTTPException(status_code=404, detail="分类不存在")

    # 检查是否有关联博客
    blog_count = await db.execute(
        select(func.count()).select_from(Blog).where(
            and_(Blog.category_id == category_id, Blog.is_deleted == False)
        )
    )
    if blog_count.scalar() > 0:
        raise HTTPException(status_code=400, detail="该分类下还有博客，无法删除")

    await db.delete(category)
    await db.commit()
    return {"message": "已删除"}
