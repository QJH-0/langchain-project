"""评论管理相关 Schema"""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class CommentBase(BaseModel):
    """评论基础信息"""
    content: str = Field(..., min_length=1, max_length=5000, description="评论内容")
    parent_id: str | None = Field(None, description="父评论 ID（用于回复）")


class CommentCreate(CommentBase):
    """评论创建"""
    blog_id: str = Field(..., description="博客 ID")


class CommentUpdate(BaseModel):
    """评论更新"""
    content: str | None = Field(None, min_length=1, max_length=5000, description="评论内容")
    is_approved: bool | None = Field(None, description="是否审核通过")


class CommentResponse(BaseModel):
    """评论响应"""
    id: str
    content: str
    blog_id: str
    author_id: str
    parent_id: str | None
    is_approved: bool
    like_count: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class CommentListResponse(BaseModel):
    """评论列表响应（简化版）"""
    id: str
    content: str
    author_id: str
    parent_id: str | None
    is_approved: bool
    like_count: int
    created_at: datetime

    class Config:
        from_attributes = True
