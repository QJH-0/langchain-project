"""评论管理服务"""

from datetime import datetime
from typing import Any

from fastapi import HTTPException, status
from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession

from wxai.models.comment import Comment
from wxai.schemas.comment import (
    CommentCreate,
    CommentListResponse,
    CommentResponse,
    CommentUpdate,
)


class CommentService:
    """评论管理服务"""

    @staticmethod
    async def get_comments(
        db: AsyncSession,
        skip: int = 0,
        limit: int = 20,
        blog_id: str | None = None,
        author_id: str | None = None,
        is_approved: bool | None = None,
    ) -> tuple[list[CommentListResponse], int]:
        """获取评论列表"""
        query = select(Comment)

        # 筛选条件
        conditions = []
        if blog_id:
            conditions.append(Comment.blog_id == blog_id)
        if author_id:
            conditions.append(Comment.author_id == author_id)
        if is_approved is not None:
            conditions.append(Comment.is_approved == is_approved)
        
        # 软删除过滤
        conditions.append(Comment.deleted_at.is_(None))
        
        if conditions:
            query = query.where(and_(*conditions))

        # 获取总数
        count_query = select(Comment.id)
        if conditions:
            count_query = count_query.where(and_(*conditions))
        
        count_result = await db.execute(count_query)
        total = len(count_result.all())

        # 分页
        query = query.order_by(Comment.created_at.desc()).offset(skip).limit(limit)
        result = await db.execute(query)
        comments = result.scalars().all()

        return [CommentListResponse.model_validate(comment) for comment in comments], total

    @staticmethod
    async def get_comment(db: AsyncSession, comment_id: str) -> CommentResponse:
        """获取评论详情"""
        result = await db.execute(
            select(Comment).where(Comment.id == comment_id, Comment.deleted_at.is_(None))
        )
        comment = result.scalar_one_or_none()

        if not comment:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="评论不存在",
            )

        return CommentResponse.model_validate(comment)

    @staticmethod
    async def create_comment(db: AsyncSession, comment_data: CommentCreate, author_id: str) -> CommentResponse:
        """创建评论"""
        # 检查博客是否存在（这里简化处理，实际应该检查 Blog 表）
        # TODO: 添加博客存在性检查

        comment = Comment(
            content=comment_data.content,
            blog_id=comment_data.blog_id,
            author_id=author_id,
            parent_id=comment_data.parent_id,
            is_approved=False,  # 默认需要审核
        )

        db.add(comment)
        await db.commit()
        await db.refresh(comment)

        return CommentResponse.model_validate(comment)

    @staticmethod
    async def update_comment(db: AsyncSession, comment_id: str, comment_data: CommentUpdate) -> CommentResponse:
        """更新评论"""
        result = await db.execute(
            select(Comment).where(Comment.id == comment_id, Comment.deleted_at.is_(None))
        )
        comment = result.scalar_one_or_none()

        if not comment:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="评论不存在",
            )

        # 更新字段
        update_data = comment_data.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(comment, field, value)

        await db.commit()
        await db.refresh(comment)

        return CommentResponse.model_validate(comment)

    @staticmethod
    async def delete_comment(db: AsyncSession, comment_id: str) -> None:
        """软删除评论"""
        result = await db.execute(
            select(Comment).where(Comment.id == comment_id, Comment.deleted_at.is_(None))
        )
        comment = result.scalar_one_or_none()

        if not comment:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="评论不存在",
            )

        comment.deleted_at = datetime.now()
        await db.commit()

    @staticmethod
    async def approve_comment(db: AsyncSession, comment_id: str) -> CommentResponse:
        """审核通过评论"""
        result = await db.execute(
            select(Comment).where(Comment.id == comment_id, Comment.deleted_at.is_(None))
        )
        comment = result.scalar_one_or_none()

        if not comment:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="评论不存在",
            )

        comment.is_approved = True
        await db.commit()
        await db.refresh(comment)

        return CommentResponse.model_validate(comment)

    @staticmethod
    async def increment_like_count(db: AsyncSession, comment_id: str) -> None:
        """增加点赞数"""
        result = await db.execute(
            select(Comment).where(Comment.id == comment_id, Comment.deleted_at.is_(None))
        )
        comment = result.scalar_one_or_none()

        if comment:
            comment.like_count += 1
            await db.commit()
