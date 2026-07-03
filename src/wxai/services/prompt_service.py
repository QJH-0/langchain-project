"""Prompt 模板服务"""

import json
from datetime import datetime
from typing import Optional, Dict, Any, List
from jinja2 import Environment, BaseLoader, TemplateSyntaxError, Template
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from pydantic import ValidationError

from wxai.models.prompt import PromptTemplate
from wxai.schemas.prompt import (
    PromptTemplateCreate,
    PromptTemplateUpdate,
    PromptTemplateResponse,
    PromptTemplateRender,
    PromptTemplateRenderResponse,
)


class PromptTemplateService:
    """Prompt 模板服务"""

    def __init__(self, db: AsyncSession):
        self.db = db
        self.jinja_env = Environment(loader=BaseLoader(), autoescape=False)

    async def create_template(
        self, template_data: PromptTemplateCreate, created_by: Optional[int] = None
    ) -> PromptTemplateResponse:
        """创建 Prompt 模板"""
        # 检查名称是否已存在
        existing = await self.db.execute(
            select(PromptTemplate).where(PromptTemplate.name == template_data.name)
        )
        if existing.scalar_one_or_none():
            raise ValueError(f"模板名称 '{template_data.name}' 已存在")

        # 验证模板语法
        try:
            self.jinja_env.from_string(template_data.user_prompt)
            if template_data.system_prompt:
                self.jinja_env.from_string(template_data.system_prompt)
        except TemplateSyntaxError as e:
            raise ValueError(f"模板语法错误: {e}")

        # 创建模板
        db_template = PromptTemplate(
            name=template_data.name,
            category=template_data.category,
            version=1,
            system_prompt=template_data.system_prompt,
            user_prompt=template_data.user_prompt,
            few_shot_examples=template_data.few_shot_examples,
            variables_schema=template_data.variables_schema,
            description=template_data.description,
            tags=template_data.tags,
            created_by=created_by,
            is_active=True,
        )
        self.db.add(db_template)
        await self.db.commit()
        await self.db.refresh(db_template)

        return PromptTemplateResponse.model_validate(db_template)

    async def get_template(self, template_id: int) -> Optional[PromptTemplateResponse]:
        """获取 Prompt 模板"""
        result = await self.db.execute(
            select(PromptTemplate).where(PromptTemplate.id == template_id)
        )
        db_template = result.scalar_one_or_none()
        if not db_template:
            return None
        return PromptTemplateResponse.model_validate(db_template)

    async def get_template_by_name(self, name: str) -> Optional[PromptTemplateResponse]:
        """根据名称获取 Prompt 模板"""
        result = await self.db.execute(
            select(PromptTemplate).where(PromptTemplate.name == name)
        )
        db_template = result.scalar_one_or_none()
        if not db_template:
            return None
        return PromptTemplateResponse.model_validate(db_template)

    async def list_templates(
        self,
        category: Optional[str] = None,
        is_active: Optional[bool] = None,
        skip: int = 0,
        limit: int = 100,
    ) -> List[PromptTemplateResponse]:
        """列出 Prompt 模板"""
        query = select(PromptTemplate)
        
        if category:
            query = query.where(PromptTemplate.category == category)
        if is_active is not None:
            query = query.where(PromptTemplate.is_active == is_active)
        
        query = query.order_by(PromptTemplate.created_at.desc()).offset(skip).limit(limit)
        
        result = await self.db.execute(query)
        templates = result.scalars().all()
        return [PromptTemplateResponse.model_validate(t) for t in templates]

    async def update_template(
        self, template_id: int, template_data: PromptTemplateUpdate, updated_by: Optional[int] = None
    ) -> Optional[PromptTemplateResponse]:
        """更新 Prompt 模板"""
        result = await self.db.execute(
            select(PromptTemplate).where(PromptTemplate.id == template_id)
        )
        db_template = result.scalar_one_or_none()
        if not db_template:
            return None

        # 验证模板语法
        if template_data.user_prompt:
            try:
                self.jinja_env.from_string(template_data.user_prompt)
            except TemplateSyntaxError as e:
                raise ValueError(f"用户提示词模板语法错误: {e}")
        
        if template_data.system_prompt:
            try:
                self.jinja_env.from_string(template_data.system_prompt)
            except TemplateSyntaxError as e:
                raise ValueError(f"系统提示词模板语法错误: {e}")

        # 更新字段
        update_data = template_data.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(db_template, field, value)
        
        if updated_by:
            db_template.updated_by = updated_by

        await self.db.commit()
        await self.db.refresh(db_template)

        return PromptTemplateResponse.model_validate(db_template)

    async def delete_template(self, template_id: int) -> bool:
        """删除 Prompt 模板"""
        result = await self.db.execute(
            select(PromptTemplate).where(PromptTemplate.id == template_id)
        )
        db_template = result.scalar_one_or_none()
        if not db_template:
            return False

        await self.db.delete(db_template)
        await self.db.commit()
        return True

    async def render_template(
        self, render_request: PromptTemplateRender
    ) -> PromptTemplateRenderResponse:
        """渲染 Prompt 模板"""
        # 获取模板
        template = await self.get_template(render_request.template_id)
        if not template:
            return PromptTemplateRenderResponse(
                system_prompt=None,
                user_prompt="",
                rendered=False,
                errors=["模板不存在"]
            )

        errors = []
        rendered_system = None
        rendered_user = ""

        # 渲染系统提示词
        if template.system_prompt:
            try:
                system_template = self.jinja_env.from_string(template.system_prompt)
                rendered_system = system_template.render(**render_request.variables)
            except Exception as e:
                errors.append(f"系统提示词渲染失败: {str(e)}")

        # 渲染用户提示词
        try:
            user_template = self.jinja_env.from_string(template.user_prompt)
            rendered_user = user_template.render(**render_request.variables)
        except Exception as e:
            errors.append(f"用户提示词渲染失败: {str(e)}")

        return PromptTemplateRenderResponse(
            system_prompt=rendered_system,
            user_prompt=rendered_user,
            rendered=len(errors) == 0,
            errors=errors if errors else None
        )

    async def validate_variables(
        self, template_id: int, variables: Dict[str, Any]
    ) -> tuple[bool, List[str]]:
        """验证变量是否符合 Schema"""
        template = await self.get_template(template_id)
        if not template:
            return False, ["模板不存在"]

        if not template.variables_schema:
            return True, []

        errors = []
        # 简单验证：检查必需变量是否存在
        # TODO: 实现完整的 Schema 验证（可以使用 pydantic）
        required_vars = template.variables_schema.get("required", [])
        for var in required_vars:
            if var not in variables:
                errors.append(f"缺少必需变量: {var}")

        return len(errors) == 0, errors

    async def create_new_version(
        self, template_id: int, updated_by: Optional[int] = None
    ) -> Optional[PromptTemplateResponse]:
        """创建新版本（复制当前版本并递增版本号）"""
        result = await self.db.execute(
            select(PromptTemplate).where(PromptTemplate.id == template_id)
        )
        db_template = result.scalar_one_or_none()
        if not db_template:
            return None

        # 获取最新版本号
        latest_version_result = await self.db.execute(
            select(PromptTemplate)
            .where(PromptTemplate.name == db_template.name)
            .order_by(PromptTemplate.version.desc())
            .limit(1)
        )
        latest_template = latest_version_result.scalar_one_or_none()
        new_version = (latest_template.version + 1) if latest_template else 1

        # 创建新版本
        new_template = PromptTemplate(
            name=db_template.name,
            category=db_template.category,
            version=new_version,
            system_prompt=db_template.system_prompt,
            user_prompt=db_template.user_prompt,
            few_shot_examples=db_template.few_shot_examples,
            variables_schema=db_template.variables_schema,
            description=db_template.description,
            tags=db_template.tags,
            created_by=updated_by,
            is_active=True,
        )
        
        # 将旧版本设为非激活
        db_template.is_active = False
        
        self.db.add(new_template)
        await self.db.commit()
        await self.db.refresh(new_template)

        return PromptTemplateResponse.model_validate(new_template)
