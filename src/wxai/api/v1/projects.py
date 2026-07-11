"""项目 API 路由

提供项目的 CRUD、列表（分页/筛选）、精选项目、详情等接口。
公开接口仅返回已发布且可见的项目。
"""

import re
import logging
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select, func, and_, desc
from sqlalchemy.ext.asyncio import AsyncSession

from wxai.core.deps import get_db
from wxai.core.dependencies import get_current_user_optional
from wxai.models.content import Project
from wxai.schemas.content import (
    ProjectCreate,
    ProjectUpdate,
    ProjectResponse,
    ProjectListResponse,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/projects", tags=["Projects"])


# ==================== 工具函数 ====================


def _slugify(text: str) -> str:
    """将文本转为 URL 友好的 slug"""
    slug = re.sub(r'[^\w\s-]', '', text.lower()).strip()
    slug = re.sub(r'[\s_]+', '-', slug)
    return slug or f"project-{int(datetime.utcnow().timestamp())}"


def _project_to_response(project: Project) -> ProjectResponse:
    """将 Project ORM 对象转换为响应模型"""
    return ProjectResponse(
        id=project.id,
        title=project.title,
        slug=project.slug,
        description=project.description,
        content=project.content,
        tech_stack=project.tech_stack or [],
        github_url=project.github_url,
        demo_url=project.demo_url,
        cover_url=project.cover_url,
        status=project.status,
        visible=project.visible,
        featured=project.featured,
        order_index=project.order_index,
        stars=project.stars,
        start_date=project.start_date,
        end_date=project.end_date,
        published_at=project.published_at,
        created_at=project.created_at,
        updated_at=project.updated_at,
    )


# ==================== 公开接口 ====================


@router.get("", response_model=ProjectListResponse)
async def list_projects(
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100),
    tech_stack: Optional[str] = None,
    is_featured: Optional[bool] = None,
    status: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
):
    """获取项目列表（公开接口，默认仅返回已发布项目；status=all 返回所有）"""
    conditions = [
        Project.is_deleted == False,
    ]

    # 公开接口默认只看已发布；status=all 返回所有状态（管理后台用）
    effective_status = status or "published"
    if effective_status != "all":
        conditions.append(Project.status == effective_status)
        conditions.append(Project.visible == True)

    if is_featured is not None:
        conditions.append(Project.featured == is_featured)

    query = select(Project).where(and_(*conditions))

    # 技术栈筛选
    if tech_stack:
        # tech_stack 是 JSON 数组，使用 like 模糊匹配
        query = query.where(Project.tech_stack.cast(str).like(f'%"{tech_stack}"%'))

    # 排序：先按 featured，再按 order_index
    query = query.order_by(desc(Project.featured), Project.order_index)

    # 总数
    count_query = select(func.count()).select_from(Project).where(and_(*conditions))
    if tech_stack:
        count_query = count_query.where(Project.tech_stack.cast(str).like(f'%"{tech_stack}"%'))

    total_result = await db.execute(count_query)
    total = total_result.scalar() or 0

    # 分页
    query = query.offset((page - 1) * page_size).limit(page_size)
    result = await db.execute(query)
    projects = result.scalars().all()

    return ProjectListResponse(
        items=[_project_to_response(p) for p in projects],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/featured", response_model=list[ProjectResponse])
async def get_featured_projects(
    limit: int = Query(6, ge=1, le=50),
    db: AsyncSession = Depends(get_db),
):
    """获取精选项目"""
    query = (
        select(Project)
        .where(
            and_(
                Project.is_deleted == False,
                Project.visible == True,
                Project.status == "published",
                Project.featured == True,
            )
        )
        .order_by(Project.order_index)
        .limit(limit)
    )
    result = await db.execute(query)
    projects = result.scalars().all()
    return [_project_to_response(p) for p in projects]


@router.get("/{slug}", response_model=ProjectResponse)
async def get_project_detail(
    slug: str,
    db: AsyncSession = Depends(get_db),
):
    """获取项目详情"""
    query = select(Project).where(
        and_(
            Project.slug == slug,
            Project.is_deleted == False,
        )
    )
    result = await db.execute(query)
    project = result.scalar_one_or_none()

    if not project:
        raise HTTPException(status_code=404, detail="项目不存在")

    if project.status != "published" or not project.visible:
        raise HTTPException(status_code=404, detail="项目不存在")

    return _project_to_response(project)


# ==================== 管理接口（需要认证） ====================


@router.post("", response_model=ProjectResponse, status_code=status.HTTP_201_CREATED)
async def create_project(
    project_data: ProjectCreate,
    db: AsyncSession = Depends(get_db),
    current_user: Optional[dict] = Depends(get_current_user_optional),
):
    """创建项目（需要认证）"""
    if current_user is None:
        raise HTTPException(status_code=401, detail="未认证")

    # 检查 slug 唯一性
    existing = await db.execute(select(Project).where(Project.slug == project_data.slug))
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="slug 已存在")

    project = Project(
        title=project_data.title,
        slug=project_data.slug,
        description=project_data.description,
        content=project_data.content,
        tech_stack=project_data.tech_stack,
        github_url=project_data.github_url,
        demo_url=project_data.demo_url,
        cover_url=project_data.cover_url,
        status=project_data.status,
        visible=project_data.visible,
        featured=project_data.featured,
        order_index=project_data.order_index,
        stars=project_data.stars,
        start_date=project_data.start_date,
        end_date=project_data.end_date,
        created_by=int(current_user.get("sub", 0)) if current_user else None,
        published_at=datetime.utcnow() if project_data.status == "published" else None,
    )
    db.add(project)
    await db.flush()
    project_id = project.id

    await db.commit()

    # 直接构建响应（避免 db.refresh() 在异步模式下触发 MissingGreenlet）
    now = datetime.utcnow()
    return ProjectResponse(
        id=project_id,
        title=project_data.title,
        slug=project_data.slug,
        description=project_data.description,
        content=project_data.content,
        tech_stack=project_data.tech_stack,
        github_url=project_data.github_url,
        demo_url=project_data.demo_url,
        cover_url=project_data.cover_url,
        status=project_data.status,
        visible=project_data.visible,
        featured=project_data.featured,
        order_index=project_data.order_index,
        stars=project_data.stars,
        start_date=project_data.start_date,
        end_date=project_data.end_date,
        published_at=project.published_at,
        created_at=now,
        updated_at=now,
    )


@router.put("/{project_id}", response_model=ProjectResponse)
async def update_project(
    project_id: int,
    project_data: ProjectUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: Optional[dict] = Depends(get_current_user_optional),
):
    """更新项目（需要认证）"""
    if current_user is None:
        raise HTTPException(status_code=401, detail="未认证")

    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="项目不存在")

    update_data = project_data.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(project, key, value)

    if project_data.status == "published" and not project.published_at:
        project.published_at = datetime.utcnow()

    # 在 commit 前保存响应数据（commit 后属性可能过期）
    resp_data = {
        "id": project.id,
        "title": project.title,
        "slug": project.slug,
        "description": project.description,
        "content": project.content,
        "tech_stack": project.tech_stack or [],
        "github_url": project.github_url,
        "demo_url": project.demo_url,
        "cover_url": project.cover_url,
        "status": project.status,
        "visible": project.visible,
        "featured": project.featured,
        "order_index": project.order_index,
        "stars": project.stars,
        "start_date": project.start_date,
        "end_date": project.end_date,
        "published_at": project.published_at,
        "created_at": project.created_at,
        "updated_at": datetime.utcnow(),
    }

    await db.commit()

    return ProjectResponse(**resp_data)


@router.delete("/{project_id}")
async def delete_project(
    project_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: Optional[dict] = Depends(get_current_user_optional),
):
    """删除项目（软删除，需要认证）"""
    if current_user is None:
        raise HTTPException(status_code=401, detail="未认证")

    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="项目不存在")

    project.is_deleted = True
    await db.commit()
    return {"message": "已删除"}
