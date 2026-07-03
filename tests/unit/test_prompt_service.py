"""Prompt 模板服务单元测试"""

import pytest
from sqlalchemy.ext.asyncio import AsyncSession
from wxai.services.prompt_service import PromptTemplateService
from wxai.schemas.prompt import PromptTemplateCreate, PromptTemplateRender


@pytest.mark.asyncio
async def test_create_template(db: AsyncSession):
    """测试创建 Prompt 模板"""
    service = PromptTemplateService(db)
    
    template_data = PromptTemplateCreate(
        name="test_template",
        category="test",
        user_prompt="Hello {{ name }}",
        description="测试模板"
    )
    
    template = await service.create_template(template_data)
    assert template.id is not None
    assert template.name == "test_template"
    assert template.version == 1
    assert template.is_active is True


@pytest.mark.asyncio
async def test_render_template(db: AsyncSession):
    """测试渲染 Prompt 模板"""
    service = PromptTemplateService(db)
    
    # 创建模板
    template_data = PromptTemplateCreate(
        name="render_test",
        category="test",
        user_prompt="Hello {{ name }}, you are {{ age }} years old.",
        description="渲染测试模板"
    )
    template = await service.create_template(template_data)
    
    # 渲染模板
    render_request = PromptTemplateRender(
        template_id=template.id,
        variables={"name": "Alice", "age": 30}
    )
    result = await service.render_template(render_request)
    
    assert result.rendered is True
    assert "Alice" in result.user_prompt
    assert "30" in result.user_prompt


@pytest.mark.asyncio
async def test_render_template_with_missing_variable(db: AsyncSession):
    """测试渲染模板时缺少变量"""
    service = PromptTemplateService(db)
    
    template_data = PromptTemplateCreate(
        name="missing_var_test",
        category="test",
        user_prompt="Hello {{ name }}",
        description="缺少变量测试"
    )
    template = await service.create_template(template_data)
    
    render_request = PromptTemplateRender(
        template_id=template.id,
        variables={}  # 缺少 name 变量
    )
    result = await service.render_template(render_request)
    
    # Jinja2 会在渲染时报错
    assert result.rendered is False
    assert result.errors is not None


@pytest.mark.asyncio
async def test_template_syntax_error(db: AsyncSession):
    """测试模板语法错误"""
    service = PromptTemplateService(db)
    
    template_data = PromptTemplateCreate(
        name="syntax_error",
        category="test",
        user_prompt="Hello {{ name",  # 语法错误：缺少闭合括号
        description="语法错误测试"
    )
    
    with pytest.raises(ValueError, match="模板语法错误"):
        await service.create_template(template_data)


@pytest.mark.asyncio
async def test_list_templates(db: AsyncSession):
    """测试列出模板"""
    service = PromptTemplateService(db)
    
    # 创建多个模板
    for i in range(3):
        template_data = PromptTemplateCreate(
            name=f"template_{i}",
            category="test",
            user_prompt=f"Template {i}",
        )
        await service.create_template(template_data)
    
    # 列出模板
    templates = await service.list_templates(category="test")
    assert len(templates) >= 3


@pytest.mark.asyncio
async def test_update_template(db: AsyncSession):
    """测试更新模板"""
    service = PromptTemplateService(db)
    
    template_data = PromptTemplateCreate(
        name="update_test",
        category="test",
        user_prompt="Original",
    )
    template = await service.create_template(template_data)
    
    # 更新模板
    from wxai.schemas.prompt import PromptTemplateUpdate
    update_data = PromptTemplateUpdate(
        user_prompt="Updated",
        description="Updated description"
    )
    updated = await service.update_template(template.id, update_data)
    
    assert updated.user_prompt == "Updated"
    assert updated.description == "Updated description"


@pytest.mark.asyncio
async def test_delete_template(db: AsyncSession):
    """测试删除模板"""
    service = PromptTemplateService(db)
    
    template_data = PromptTemplateCreate(
        name="delete_test",
        category="test",
        user_prompt="To be deleted",
    )
    template = await service.create_template(template_data)
    
    # 删除模板
    success = await service.delete_template(template.id)
    assert success is True
    
    # 验证已删除
    deleted = await service.get_template(template.id)
    assert deleted is None
