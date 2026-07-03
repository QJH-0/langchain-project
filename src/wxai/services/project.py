"""项目管理服务"""

from typing import Any

import httpx
from fastapi import HTTPException, status
from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession

from wxai.models.project import Project
from wxai.schemas.project import (
    ProjectCreate,
    ProjectListResponse,
    ProjectResponse,
    ProjectUpdate,
)


class ProjectService:
    """项目管理服务"""

    @staticmethod
    async def get_projects(
        db: AsyncSession,
        skip: int = 0,
        limit: int = 20,
        status: str | None = None,
        is_featured: bool | None = None,
        is_pinned: bool | None = None,
    ) -> tuple[list[ProjectListResponse], int]:
        """获取项目列表"""
        query = select(Project)

        # 筛选条件
        conditions = []
        if status:
            conditions.append(Project.status == status)
        if is_featured is not None:
            conditions.append(Project.is_featured == is_featured)
        if is_pinned is not None:
            conditions.append(Project.is_pinned == is_pinned)
        
        # 软删除过滤
        conditions.append(Project.deleted_at.is_(None))
        
        if conditions:
            query = query.where(and_(*conditions))

        # 获取总数
        count_query = select(Project.id)
        if conditions:
            count_query = count_query.where(and_(*conditions))
        
        count_result = await db.execute(count_query)
        total = len(count_result.all())

        # 分页，置顶项目优先
        query = query.order_by(Project.is_pinned.desc(), Project.sort_order, Project.created_at.desc())
        query = query.offset(skip).limit(limit)
        result = await db.execute(query)
        projects = result.scalars().all()

        return [ProjectListResponse.model_validate(project) for project in projects], total

    @staticmethod
    async def get_project(db: AsyncSession, project_id: str) -> ProjectResponse:
        """获取项目详情"""
        result = await db.execute(
            select(Project).where(Project.id == project_id, Project.deleted_at.is_(None))
        )
        project = result.scalar_one_or_none()

        if not project:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="项目不存在",
            )

        return ProjectResponse.model_validate(project)

    @staticmethod
    async def get_project_by_slug(db: AsyncSession, slug: str) -> ProjectResponse:
        """通过 slug 获取项目"""
        result = await db.execute(
            select(Project).where(Project.slug == slug, Project.deleted_at.is_(None))
        )
        project = result.scalar_one_or_none()

        if not project:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="项目不存在",
            )

        return ProjectResponse.model_validate(project)

    @staticmethod
    async def create_project(db: AsyncSession, project_data: ProjectCreate) -> ProjectResponse:
        """创建项目"""
        # 检查 slug 是否已存在
        result = await db.execute(select(Project).where(Project.slug == project_data.slug))
        if result.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Slug 已存在",
            )

        # 验证 GitHub URL
        if project_data.github_url:
            project = Project(**project_data.model_dump())
            if not project.validate_github_url():
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="GitHub URL 格式无效",
                )

        project = Project(**project_data.model_dump())
        db.add(project)
        await db.commit()
        await db.refresh(project)

        return ProjectResponse.model_validate(project)

    @staticmethod
    async def update_project(db: AsyncSession, project_id: str, project_data: ProjectUpdate) -> ProjectResponse:
        """更新项目"""
        result = await db.execute(
            select(Project).where(Project.id == project_id, Project.deleted_at.is_(None))
        )
        project = result.scalar_one_or_none()

        if not project:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="项目不存在",
            )

        # 更新字段
        update_data = project_data.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(project, field, value)

        # 验证 GitHub URL
        if "github_url" in update_data and update_data["github_url"]:
            if not project.validate_github_url():
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="GitHub URL 格式无效",
                )

        await db.commit()
        await db.refresh(project)

        return ProjectResponse.model_validate(project)

    @staticmethod
    async def delete_project(db: AsyncSession, project_id: str) -> None:
        """软删除项目"""
        result = await db.execute(
            select(Project).where(Project.id == project_id, Project.deleted_at.is_(None))
        )
        project = result.scalar_one_or_none()

        if not project:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="项目不存在",
            )

        from datetime import datetime
        project.deleted_at = datetime.now()
        await db.commit()

    @staticmethod
    async def sync_github_stars(db: AsyncSession, project_id: str) -> ProjectResponse:
        """同步 GitHub 星标数"""
        result = await db.execute(
            select(Project).where(Project.id == project_id, Project.deleted_at.is_(None))
        )
        project = result.scalar_one_or_none()

        if not project:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="项目不存在",
            )

        if not project.github_url:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="项目未配置 GitHub URL",
            )

        owner_repo = project.get_github_owner_repo()
        if not owner_repo:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="无法解析 GitHub URL",
            )

        owner, repo = owner_repo
        api_url = f"https://api.github.com/repos/{owner}/{repo}"

        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.get(api_url)
                if response.status_code == 200:
                    data = response.json()
                    project.star_count = data.get("stargazers_count", 0)
                    await db.commit()
                    await db.refresh(project)
                else:
                    raise HTTPException(
                        status_code=status.HTTP_502_BAD_GATEWAY,
                        detail="GitHub API 请求失败",
                    )
        except httpx.RequestError as e:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"GitHub API 请求错误: {str(e)}",
            )

        return ProjectResponse.model_validate(project)
