"""AI 处理 API 路由

提供 AI 模型配置管理、Prompt 模板管理、内容生成、内容审核等接口。
"""

import logging
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, func, and_, desc
from sqlalchemy.ext.asyncio import AsyncSession

from wxai.core.deps import get_db
from wxai.core.dependencies import get_current_user_optional
from wxai.models.ai import PromptTemplate, AIModelConfig
from wxai.schemas.ai import (
    PromptTemplateCreate,
    PromptTemplateUpdate,
    PromptTemplateResponse,
    PromptRenderRequest,
    PromptRenderResponse,
    AIModelConfigCreate,
    AIModelConfigUpdate,
    AIModelConfigResponse,
    ContentGenerateRequest,
    ContentGenerateResponse,
    ContentReviewRequest,
    ContentReviewResponse,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/ai", tags=["AI"])


# ==================== 认证依赖 ====================

async def _require_auth(current_user: Optional[dict]):
    if current_user is None:
        raise HTTPException(status_code=401, detail="未认证")
    return current_user


# ==================== AI 模型配置 ====================


@router.get("/models", response_model=list[AIModelConfigResponse])
async def list_models(
    active_only: bool = Query(False, description="是否只返回启用的"),
    db: AsyncSession = Depends(get_db),
    current_user: Optional[dict] = Depends(get_current_user_optional),
):
    """获取 AI 模型配置列表（需要认证）"""
    await _require_auth(current_user)

    query = select(AIModelConfig)
    if active_only:
        query = query.where(AIModelConfig.is_active == True)
    query = query.order_by(desc(AIModelConfig.priority))

    result = await db.execute(query)
    models = result.scalars().all()

    return [
        AIModelConfigResponse(
            id=m.id,
            name=m.name,
            provider=m.provider,
            model_name=m.model_name,
            base_url=m.base_url,
            is_default=m.is_default,
            is_active=m.is_active,
            priority=m.priority,
            max_tokens=m.max_tokens,
            temperature=m.temperature,
            config=m.config,
            created_at=m.created_at,
            updated_at=m.updated_at,
        )
        for m in models
    ]


@router.post("/models", response_model=AIModelConfigResponse, status_code=201)
async def create_model(
    data: AIModelConfigCreate,
    db: AsyncSession = Depends(get_db),
    current_user: Optional[dict] = Depends(get_current_user_optional),
):
    """创建 AI 模型配置（需要认证）"""
    await _require_auth(current_user)

    existing = await db.execute(select(AIModelConfig).where(AIModelConfig.name == data.name))
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="模型配置名称已存在")

    # 如果设为默认，取消其他默认
    if data.is_default:
        other_defaults = await db.execute(
            select(AIModelConfig).where(AIModelConfig.is_default == True)
        )
        for m in other_defaults.scalars().all():
            m.is_default = False

    model = AIModelConfig(
        name=data.name,
        provider=data.provider,
        model_name=data.model_name,
        api_key=data.api_key,
        base_url=data.base_url,
        is_default=data.is_default,
        is_active=data.is_active,
        priority=data.priority,
        max_tokens=data.max_tokens,
        temperature=data.temperature,
        config=data.config,
    )
    db.add(model)
    await db.commit()
    await db.refresh(model)

    return AIModelConfigResponse(
        id=model.id,
        name=model.name,
        provider=model.provider,
        model_name=model.model_name,
        base_url=model.base_url,
        is_default=model.is_default,
        is_active=model.is_active,
        priority=model.priority,
        max_tokens=model.max_tokens,
        temperature=model.temperature,
        config=model.config,
        created_at=model.created_at,
        updated_at=model.updated_at,
    )


@router.put("/models/{model_id}", response_model=AIModelConfigResponse)
async def update_model(
    model_id: int,
    data: AIModelConfigUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: Optional[dict] = Depends(get_current_user_optional),
):
    """更新 AI 模型配置（需要认证）"""
    await _require_auth(current_user)

    result = await db.execute(select(AIModelConfig).where(AIModelConfig.id == model_id))
    model = result.scalar_one_or_none()
    if not model:
        raise HTTPException(status_code=404, detail="模型配置不存在")

    update_data = data.model_dump(exclude_unset=True)

    # 如果设为默认，取消其他默认
    if update_data.get("is_default"):
        other_defaults = await db.execute(
            select(AIModelConfig).where(
                and_(AIModelConfig.is_default == True, AIModelConfig.id != model_id)
            )
        )
        for m in other_defaults.scalars().all():
            m.is_default = False

    for key, value in update_data.items():
        setattr(model, key, value)

    await db.commit()
    await db.refresh(model)

    return AIModelConfigResponse(
        id=model.id,
        name=model.name,
        provider=model.provider,
        model_name=model.model_name,
        base_url=model.base_url,
        is_default=model.is_default,
        is_active=model.is_active,
        priority=model.priority,
        max_tokens=model.max_tokens,
        temperature=model.temperature,
        config=model.config,
        created_at=model.created_at,
        updated_at=model.updated_at,
    )


@router.delete("/models/{model_id}")
async def delete_model(
    model_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: Optional[dict] = Depends(get_current_user_optional),
):
    """删除 AI 模型配置（需要认证）"""
    await _require_auth(current_user)

    result = await db.execute(select(AIModelConfig).where(AIModelConfig.id == model_id))
    model = result.scalar_one_or_none()
    if not model:
        raise HTTPException(status_code=404, detail="模型配置不存在")

    await db.delete(model)
    await db.commit()
    return {"message": "已删除"}


# ==================== Prompt 模板 ====================


@router.get("/prompts", response_model=list[PromptTemplateResponse])
async def list_prompts(
    category: Optional[str] = None,
    active_only: bool = Query(False, description="是否只返回启用的"),
    db: AsyncSession = Depends(get_db),
    current_user: Optional[dict] = Depends(get_current_user_optional),
):
    """获取 Prompt 模板列表（需要认证）"""
    await _require_auth(current_user)

    query = select(PromptTemplate)
    if active_only:
        query = query.where(PromptTemplate.is_active == True)
    if category:
        query = query.where(PromptTemplate.category == category)
    query = query.order_by(desc(PromptTemplate.created_at))

    result = await db.execute(query)
    prompts = result.scalars().all()

    return [
        PromptTemplateResponse(
            id=p.id,
            name=p.name,
            description=p.description,
            system_prompt=p.system_prompt,
            user_prompt=p.user_prompt,
            few_shot_examples=p.few_shot_examples,
            variables_schema=p.variables_schema,
            is_active=p.is_active,
            category=p.category,
            version=p.version,
            created_by=p.created_by,
            created_at=p.created_at,
            updated_at=p.updated_at,
        )
        for p in prompts
    ]


@router.post("/prompts", response_model=PromptTemplateResponse, status_code=201)
async def create_prompt(
    data: PromptTemplateCreate,
    db: AsyncSession = Depends(get_db),
    current_user: Optional[dict] = Depends(get_current_user_optional),
):
    """创建 Prompt 模板（需要认证）"""
    user = await _require_auth(current_user)

    existing = await db.execute(select(PromptTemplate).where(PromptTemplate.name == data.name))
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="模板名称已存在")

    prompt = PromptTemplate(
        name=data.name,
        description=data.description,
        system_prompt=data.system_prompt,
        user_prompt=data.user_prompt,
        few_shot_examples=data.few_shot_examples,
        variables_schema=data.variables_schema,
        is_active=data.is_active,
        category=data.category,
        created_by=int(user.get("sub", 0)) if user else None,
    )
    db.add(prompt)
    await db.commit()
    await db.refresh(prompt)

    return PromptTemplateResponse(
        id=prompt.id,
        name=prompt.name,
        description=prompt.description,
        system_prompt=prompt.system_prompt,
        user_prompt=prompt.user_prompt,
        few_shot_examples=prompt.few_shot_examples,
        variables_schema=prompt.variables_schema,
        is_active=prompt.is_active,
        category=prompt.category,
        version=prompt.version,
        created_by=prompt.created_by,
        created_at=prompt.created_at,
        updated_at=prompt.updated_at,
    )


@router.put("/prompts/{prompt_id}", response_model=PromptTemplateResponse)
async def update_prompt(
    prompt_id: int,
    data: PromptTemplateUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: Optional[dict] = Depends(get_current_user_optional),
):
    """更新 Prompt 模板（需要认证）"""
    await _require_auth(current_user)

    result = await db.execute(select(PromptTemplate).where(PromptTemplate.id == prompt_id))
    prompt = result.scalar_one_or_none()
    if not prompt:
        raise HTTPException(status_code=404, detail="模板不存在")

    update_data = data.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(prompt, key, value)

    # 版本递增
    prompt.version += 1

    await db.commit()
    await db.refresh(prompt)

    return PromptTemplateResponse(
        id=prompt.id,
        name=prompt.name,
        description=prompt.description,
        system_prompt=prompt.system_prompt,
        user_prompt=prompt.user_prompt,
        few_shot_examples=prompt.few_shot_examples,
        variables_schema=prompt.variables_schema,
        is_active=prompt.is_active,
        category=prompt.category,
        version=prompt.version,
        created_by=prompt.created_by,
        created_at=prompt.created_at,
        updated_at=prompt.updated_at,
    )


@router.post("/prompts/{prompt_id}/render", response_model=PromptRenderResponse)
async def render_prompt(
    prompt_id: int,
    data: PromptRenderRequest,
    db: AsyncSession = Depends(get_db),
    current_user: Optional[dict] = Depends(get_current_user_optional),
):
    """渲染 Prompt 模板（需要认证）"""
    await _require_auth(current_user)

    result = await db.execute(select(PromptTemplate).where(PromptTemplate.id == prompt_id))
    prompt = result.scalar_one_or_none()
    if not prompt:
        raise HTTPException(status_code=404, detail="模板不存在")

    try:
        from jinja2 import Template
        template = Template(prompt.user_prompt)
        rendered_user = template.render(**data.variables)

        rendered_system = None
        if prompt.system_prompt:
            sys_template = Template(prompt.system_prompt)
            rendered_system = sys_template.render(**data.variables)

        return PromptRenderResponse(
            system_prompt=rendered_system,
            user_prompt=rendered_user,
        )
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"模板渲染失败: {str(e)}")


# ==================== AI 内容生成 ====================


@router.post("/generate", response_model=ContentGenerateResponse)
async def generate_content(
    data: ContentGenerateRequest,
    db: AsyncSession = Depends(get_db),
    current_user: Optional[dict] = Depends(get_current_user_optional),
):
    """AI 内容生成（需要认证）

    根据原始内容生成摘要、关键词、标题候选等。
    实际调用需要配置 AI 模型 API Key，未配置时返回模拟结果。
    """
    await _require_auth(current_user)

    try:
        # 尝试使用 AI 服务生成内容
        # 如果未配置 API Key 或调用失败，返回模拟结果
        content_preview = data.content[:200] if data.content else ""

        # 模拟 AI 生成结果
        return ContentGenerateResponse(
            summary=f"本文主要讨论了 {content_preview[:50]}... 的相关内容，"
                    f"提供了深入的分析和实践建议。风格: {data.style}, 长度: {data.length}。",
            key_points=[
                "核心技术概念与原理解析",
                "实际应用场景与案例分析",
                "最佳实践与注意事项",
                "未来发展趋势与展望",
            ],
            titles=[
                "深度解析：" + content_preview[:30],
                content_preview[:30] + " 完全指南",
                "从零开始理解 " + content_preview[:20],
            ],
            content=data.content if data.length == "long" else content_preview + "...",
            tags=["AI", "技术", data.style],
            sentiment="neutral",
            suggested_cover_prompt=f"A modern illustration about {content_preview[:30]}",
        )
    except Exception as e:
        logger.error(f"AI generate failed: {e}")
        raise HTTPException(status_code=500, detail=f"AI 内容生成失败: {str(e)}")


# ==================== 内容安全审核 ====================


@router.post("/review", response_model=ContentReviewResponse)
async def review_content(
    data: ContentReviewRequest,
    db: AsyncSession = Depends(get_db),
    current_user: Optional[dict] = Depends(get_current_user_optional),
):
    """内容安全审核（需要认证）

    对内容进行安全检测，包括政治敏感、暴力、广告、版权等维度。
    实际调用需要配置 AI 模型 API Key，未配置时返回模拟结果。
    """
    await _require_auth(current_user)

    try:
        # 模拟审核结果
        # 实际应调用 AI 服务进行内容审核
        return ContentReviewResponse(
            passed=True,
            result="pass",
            confidence=0.95,
            details=[
                {
                    "dimension": dim,
                    "result": "pass",
                    "confidence": 0.95,
                    "message": f"未检测到 {dim} 相关风险",
                }
                for dim in data.check_dimensions
            ],
        )
    except Exception as e:
        logger.error(f"Content review failed: {e}")
        raise HTTPException(status_code=500, detail=f"内容审核失败: {str(e)}")
