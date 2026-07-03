"""项目管理 API 端点"""

from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from wxai.core.deps import get_current_user
from wxai.db.session import get_db
from wxai.models.user import User
from wxai.schemas.project import (
    ProjectCreate,
    ProjectListResponse,
    ProjectResponse,
    ProjectUpdate,
)
from wxai.services.project import ProjectService

router = APIRouter()


@router.get("", response_model=list[ProjectListResponse], tags=["Projects"])
async def get_projects(
    skip: Annotated[int, Query(0, ge=0)] = 0,
    limit: Annotated[int, Query(20, ge=1, le=100)] = 20,
    status: str | None = None,
    is_featured: bool | None = None,
    is_pinned: bool | None = None,
    db: AsyncSession = Depends(get_db),
) -> list[ProjectListResponse]:
    """获取项目列表"""
    projects, _ = await ProjectService.get_projects(db, skip, limit, status, is_featured, is_pinned)
    return projects


@router.get("/{project_id}", response_model=ProjectResponse, tags=["Projects"])
async def get_project(
    project_id: str,
    db: AsyncSession = Depends(get_db),
) -> ProjectResponse:
    """获取项目详情"""
    return await ProjectService.get_project(db, project_id)


@router.get("/slug/{slug}", response_model=ProjectResponse, tags=["Projects"])
async def get_project_by_slug(
    slug: str,
    db: AsyncSession = Depends(get_db),
) -> ProjectResponse:
    """通过 slug 获取项目"""
    return await ProjectService.get_project_by_slug(db, slug)


@router.post("", response_model=ProjectResponse, tags=["Projects"])
async def create_project(
    project_data: ProjectCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ProjectResponse:
    """创建项目"""
    return await ProjectService.create_project(db, project_data)


@router.put("/{project_id}", response_model=ProjectResponse, tags=["Projects"])
async def update_project(
    project_id: str,
    project_data: ProjectUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ProjectResponse:
    """更新项目"""
    return await ProjectService.update_project(db, project_id, project_data)


@router.delete("/{project_id}", tags=["Projects"])
async def delete_project(
    project_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, str]:
    """删除项目"""
    await ProjectService.delete_project(db, project_id)
    return {"message": "项目删除成功"}


@router.post("/{project_id}/sync-github", response_model=ProjectResponse, tags=["Projects"])
async def sync_github_stars(
    project_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ProjectResponse:
    """同步 GitHub 星标数"""
    return await ProjectService.sync_github_stars(db, project_id)
