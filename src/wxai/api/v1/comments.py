"""评论管理 API 端点"""

from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from wxai.core.deps import get_current_user
from wxai.db.session import get_db
from wxai.models.user import User
from wxai.schemas.comment import (
    CommentCreate,
    CommentListResponse,
    CommentResponse,
    CommentUpdate,
)
from wxai.services.comment import CommentService

router = APIRouter()


@router.get("", response_model=list[CommentListResponse], tags=["Comments"])
async def get_comments(
    skip: Annotated[int, Query(0, ge=0)] = 0,
    limit: Annotated[int, Query(20, ge=1, le=100)] = 20,
    blog_id: str | None = None,
    author_id: str | None = None,
    is_approved: bool | None = None,
    db: AsyncSession = Depends(get_db),
) -> list[CommentListResponse]:
    """获取评论列表"""
    comments, _ = await CommentService.get_comments(db, skip, limit, blog_id, author_id, is_approved)
    return comments


@router.get("/{comment_id}", response_model=CommentResponse, tags=["Comments"])
async def get_comment(
    comment_id: str,
    db: AsyncSession = Depends(get_db),
) -> CommentResponse:
    """获取评论详情"""
    return await CommentService.get_comment(db, comment_id)


@router.post("", response_model=CommentResponse, tags=["Comments"])
async def create_comment(
    comment_data: CommentCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> CommentResponse:
    """创建评论"""
    return await CommentService.create_comment(db, comment_data, current_user.id)


@router.put("/{comment_id}", response_model=CommentResponse, tags=["Comments"])
async def update_comment(
    comment_id: str,
    comment_data: CommentUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> CommentResponse:
    """更新评论"""
    return await CommentService.update_comment(db, comment_id, comment_data)


@router.delete("/{comment_id}", tags=["Comments"])
async def delete_comment(
    comment_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, str]:
    """删除评论"""
    await CommentService.delete_comment(db, comment_id)
    return {"message": "评论删除成功"}


@router.post("/{comment_id}/approve", response_model=CommentResponse, tags=["Comments"])
async def approve_comment(
    comment_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> CommentResponse:
    """审核通过评论"""
    return await CommentService.approve_comment(db, comment_id)


@router.post("/{comment_id}/like", tags=["Comments"])
async def like_comment(
    comment_id: str,
    db: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    """点赞评论"""
    await CommentService.increment_like_count(db, comment_id)
    return {"message": "点赞成功"}
