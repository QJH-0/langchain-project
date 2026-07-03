"""AI 处理 API 路由"""

from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from wxai.db.session import get_db
from wxai.schemas.prompt import (
    PromptTemplateCreate,
    PromptTemplateUpdate,
    PromptTemplateResponse,
    PromptTemplateRender,
    PromptTemplateRenderResponse,
)
from wxai.schemas.ai_model import (
    AIModelConfigCreate,
    AIModelConfigUpdate,
    AIModelConfigResponse,
    AIModelHealthCheck,
)
from wxai.schemas.ai_task import (
    AITaskCreate,
    AITaskUpdate,
    AITaskResponse,
    NewsGenerationRequest,
    NewsGenerationResponse,
    ContentModerationRequest,
    ContentModerationResponse,
    TaskStatusEnum,
)
from wxai.services.prompt_service import PromptTemplateService
from wxai.services.model_router import ModelRouterService
from wxai.services.news_generation import NewsGenerationService
from wxai.services.content_moderation import ContentModerationService


router = APIRouter(prefix="/ai", tags=["AI Processing"])


# ==================== Prompt 模板管理 ====================

@router.post("/prompts", response_model=PromptTemplateResponse, status_code=status.HTTP_201_CREATED)
async def create_prompt_template(
    template_data: PromptTemplateCreate,
    db: AsyncSession = Depends(get_db),
):
    """创建 Prompt 模板"""
    service = PromptTemplateService(db)
    try:
        return await service.create_template(template_data)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.get("/prompts/{template_id}", response_model=PromptTemplateResponse)
async def get_prompt_template(
    template_id: int,
    db: AsyncSession = Depends(get_db),
):
    """获取 Prompt 模板"""
    service = PromptTemplateService(db)
    template = await service.get_template(template_id)
    if not template:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="模板不存在")
    return template


@router.get("/prompts/name/{name}", response_model=PromptTemplateResponse)
async def get_prompt_template_by_name(
    name: str,
    db: AsyncSession = Depends(get_db),
):
    """根据名称获取 Prompt 模板"""
    service = PromptTemplateService(db)
    template = await service.get_template_by_name(name)
    if not template:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="模板不存在")
    return template


@router.get("/prompts", response_model=list[PromptTemplateResponse])
async def list_prompt_templates(
    category: Optional[str] = None,
    is_active: Optional[bool] = None,
    skip: int = 0,
    limit: int = 100,
    db: AsyncSession = Depends(get_db),
):
    """列出 Prompt 模板"""
    service = PromptTemplateService(db)
    return await service.list_templates(category=category, is_active=is_active, skip=skip, limit=limit)


@router.put("/prompts/{template_id}", response_model=PromptTemplateResponse)
async def update_prompt_template(
    template_id: int,
    template_data: PromptTemplateUpdate,
    db: AsyncSession = Depends(get_db),
):
    """更新 Prompt 模板"""
    service = PromptTemplateService(db)
    template = await service.update_template(template_id, template_data)
    if not template:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="模板不存在")
    return template


@router.delete("/prompts/{template_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_prompt_template(
    template_id: int,
    db: AsyncSession = Depends(get_db),
):
    """删除 Prompt 模板"""
    service = PromptTemplateService(db)
    success = await service.delete_template(template_id)
    if not success:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="模板不存在")


@router.post("/prompts/render", response_model=PromptTemplateRenderResponse)
async def render_prompt_template(
    render_request: PromptTemplateRender,
    db: AsyncSession = Depends(get_db),
):
    """渲染 Prompt 模板"""
    service = PromptTemplateService(db)
    return await service.render_template(render_request)


@router.post("/prompts/{template_id}/version", response_model=PromptTemplateResponse)
async def create_prompt_template_version(
    template_id: int,
    db: AsyncSession = Depends(get_db),
):
    """创建 Prompt 模板新版本"""
    service = PromptTemplateService(db)
    template = await service.create_new_version(template_id)
    if not template:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="模板不存在")
    return template


# ==================== AI 模型配置管理 ====================

@router.post("/models", response_model=AIModelConfigResponse, status_code=status.HTTP_201_CREATED)
async def create_model_config(
    config_data: AIModelConfigCreate,
    db: AsyncSession = Depends(get_db),
):
    """创建 AI 模型配置"""
    service = ModelRouterService(db)
    try:
        return await service.create_model_config(config_data)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.get("/models/{config_id}", response_model=AIModelConfigResponse)
async def get_model_config(
    config_id: int,
    db: AsyncSession = Depends(get_db),
):
    """获取 AI 模型配置"""
    service = ModelRouterService(db)
    config = await service.get_model_config(config_id)
    if not config:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="模型配置不存在")
    return config


@router.get("/models", response_model=list[AIModelConfigResponse])
async def list_model_configs(
    provider: Optional[str] = None,
    is_enabled: Optional[bool] = None,
    is_healthy: Optional[bool] = None,
    db: AsyncSession = Depends(get_db),
):
    """列出 AI 模型配置"""
    service = ModelRouterService(db)
    return await service.list_models(provider=provider, is_enabled=is_enabled, is_healthy=is_healthy)


@router.put("/models/{config_id}", response_model=AIModelConfigResponse)
async def update_model_config(
    config_id: int,
    config_data: AIModelConfigUpdate,
    db: AsyncSession = Depends(get_db),
):
    """更新 AI 模型配置"""
    service = ModelRouterService(db)
    config = await service.update_model_config(config_id, config_data)
    if not config:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="模型配置不存在")
    return config


@router.delete("/models/{config_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_model_config(
    config_id: int,
    db: AsyncSession = Depends(get_db),
):
    """删除 AI 模型配置"""
    service = ModelRouterService(db)
    success = await service.delete_model_config(config_id)
    if not success:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="模型配置不存在")


@router.post("/models/{config_id}/health", response_model=AIModelHealthCheck)
async def check_model_health(
    config_id: int,
    db: AsyncSession = Depends(get_db),
):
    """检查 AI 模型健康状态"""
    service = ModelRouterService(db)
    return await service.health_check(config_id)


# ==================== 新闻内容生成 ====================

@router.post("/generate/news", response_model=NewsGenerationResponse)
async def generate_news_content(
    request: NewsGenerationRequest,
    user_id: Optional[int] = None,
    news_article_id: Optional[int] = None,
    db: AsyncSession = Depends(get_db),
):
    """生成新闻内容"""
    service = NewsGenerationService(db)
    return await service.generate_news(request, user_id=user_id, news_article_id=news_article_id)


@router.get("/tasks/{task_id}", response_model=AITaskResponse)
async def get_ai_task(
    task_id: int,
    db: AsyncSession = Depends(get_db),
):
    """获取 AI 任务状态"""
    service = NewsGenerationService(db)
    task = await service.get_task_status(task_id)
    if not task:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="任务不存在")
    return task


@router.get("/tasks", response_model=list[AITaskResponse])
async def list_ai_tasks(
    user_id: Optional[int] = None,
    status: Optional[TaskStatusEnum] = None,
    task_type: Optional[str] = None,
    skip: int = 0,
    limit: int = 100,
    db: AsyncSession = Depends(get_db),
):
    """列出 AI 任务"""
    service = NewsGenerationService(db)
    return await service.list_tasks(user_id=user_id, status=status, task_type=task_type, skip=skip, limit=limit)


# ==================== 内容审核 ====================

@router.post("/moderate", response_model=ContentModerationResponse)
async def moderate_content(
    request: ContentModerationRequest,
    db: AsyncSession = Depends(get_db),
):
    """审核内容"""
    service = ContentModerationService(db)
    return await service.moderate_content(request)
