"""Prompt 模板 Schema"""

from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field, field_validator


class PromptTemplateCreate(BaseModel):
    """创建 Prompt 模板请求"""
    name: str = Field(..., min_length=1, max_length=100, description="模板名称")
    category: str = Field(..., min_length=1, max_length=50, description="模板分类")
    system_prompt: Optional[str] = Field(None, description="系统提示词")
    user_prompt: str = Field(..., min_length=1, description="用户提示词模板")
    few_shot_examples: Optional[List[Dict[str, Any]]] = Field(None, description="少样本示例")
    variables_schema: Optional[Dict[str, Any]] = Field(None, description="变量 Schema 定义")
    description: Optional[str] = Field(None, description="模板描述")
    tags: Optional[List[str]] = Field(None, description="标签列表")


class PromptTemplateUpdate(BaseModel):
    """更新 Prompt 模板请求"""
    system_prompt: Optional[str] = Field(None, description="系统提示词")
    user_prompt: Optional[str] = Field(None, description="用户提示词模板")
    few_shot_examples: Optional[List[Dict[str, Any]]] = Field(None, description="少样本示例")
    variables_schema: Optional[Dict[str, Any]] = Field(None, description="变量 Schema 定义")
    description: Optional[str] = Field(None, description="模板描述")
    tags: Optional[List[str]] = Field(None, description="标签列表")
    is_active: Optional[bool] = Field(None, description="是否激活")


class PromptTemplateResponse(BaseModel):
    """Prompt 模板响应"""
    id: int
    name: str
    category: str
    version: int
    is_active: bool
    system_prompt: Optional[str]
    user_prompt: str
    few_shot_examples: Optional[List[Dict[str, Any]]]
    variables_schema: Optional[Dict[str, Any]]
    description: Optional[str]
    tags: Optional[List[str]]
    created_by: Optional[int]
    updated_by: Optional[int]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class PromptTemplateRender(BaseModel):
    """渲染 Prompt 模板请求"""
    template_id: int = Field(..., description="模板 ID")
    variables: Dict[str, Any] = Field(..., description="变量值")


class PromptTemplateRenderResponse(BaseModel):
    """渲染 Prompt 模板响应"""
    system_prompt: Optional[str]
    user_prompt: str
    rendered: bool
    errors: Optional[List[str]] = None
