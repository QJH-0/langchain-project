"""标签管理 API 端点"""

from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from wxai.core.deps import get_current_user
from wxai.db.session import get_db
from wxai.models.user import User
from wxai.schemas.blog import TagCreate, TagResponse, TagUpdate
from wxai.services.blog import TagService

router = APIRouter()


@router.get("", response_model=list[TagResponse], tags=["Tags"])
async def get_tags(
    skip: Annotated[int, Query(0, ge=0)] = 0,
    limit: Annotated[int, Query(100, ge=1, le=100)] = 100,
    is_active: bool | None = None,
    db: AsyncSession = Depends(get_db),
) -> list[TagResponse]:
    """获取标签列表"""
    return await TagService.get_tags(db, skip, limit, is_active)


@router.get("/{tag_id}", response_model=TagResponse, tags=["Tags"])
async def get_tag(
    tag_id: str,
    db: AsyncSession = Depends(get_db),
) -> TagResponse:
    """获取标签详情"""
    return await TagService.get_tag(db, tag_id)


@router.post("", response_model=TagResponse, tags=["Tags"])
async def create_tag(
    tag_data: TagCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> TagResponse:
    """创建标签"""
    return await TagService.create_tag(db, tag_data)


@router.put("/{tag_id}", response_model=TagResponse, tags=["Tags"])
async def update_tag(
    tag_id: str,
    tag_data: TagUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> TagResponse:
    """更新标签"""
    return await TagService.update_tag(db, tag_id, tag_data)


@router.delete("/{tag_id}", tags=["Tags"])
async def delete_tag(
    tag_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, str]:
    """删除标签"""
    await TagService.delete_tag(db, tag_id)
    return {"message": "标签删除成功"}
