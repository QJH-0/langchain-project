"""AI 处理相关 Schema"""

from datetime import datetime
from typing import Optional, Any

from pydantic import BaseModel, Field


# ==================== Prompt 模板 ====================

class PromptTemplateBase(BaseModel):
    name: str = Field(..., max_length=100, description="模板名称")
    description: Optional[str] = Field(None, max_length=500)
    system_prompt: Optional[str] = None
    user_prompt: str = Field(..., description="用户提示模板 (Jinja2)")
    few_shot_examples: Optional[list] = None
    variables_schema: Optional[dict] = None
    is_active: bool = True
    category: str = Field("general", max_length=50)


class PromptTemplateCreate(PromptTemplateBase):
    pass


class PromptTemplateUpdate(BaseModel):
    name: Optional[str] = Field(None, max_length=100)
    description: Optional[str] = Field(None, max_length=500)
    system_prompt: Optional[str] = None
    user_prompt: Optional[str] = None
    few_shot_examples: Optional[list] = None
    variables_schema: Optional[dict] = None
    is_active: Optional[bool] = None
    category: Optional[str] = Field(None, max_length=50)


class PromptTemplateResponse(PromptTemplateBase):
    id: int
    version: int = 1
    created_by: Optional[int] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class PromptRenderRequest(BaseModel):
    variables: dict = Field(default_factory=dict, description="模板变量")


class PromptRenderResponse(BaseModel):
    system_prompt: Optional[str] = None
    user_prompt: str


# ==================== AI 模型配置 ====================

class AIModelConfigBase(BaseModel):
    name: str = Field(..., max_length=100, description="模型配置名称")
    provider: str = Field(..., max_length=50, description="提供商: openai/anthropic/ollama")
    model_name: str = Field(..., max_length=100, description="模型名称")
    api_key: Optional[str] = Field(None, max_length=500)
    base_url: Optional[str] = Field(None, max_length=500)
    is_default: bool = False
    is_active: bool = True
    priority: int = 0
    max_tokens: int = 4096
    temperature: float = 0.7
    config: Optional[dict] = None


class AIModelConfigCreate(AIModelConfigBase):
    pass


class AIModelConfigUpdate(BaseModel):
    name: Optional[str] = Field(None, max_length=100)
    model_name: Optional[str] = Field(None, max_length=100)
    api_key: Optional[str] = Field(None, max_length=500)
    base_url: Optional[str] = Field(None, max_length=500)
    is_default: Optional[bool] = None
    is_active: Optional[bool] = None
    priority: Optional[int] = None
    max_tokens: Optional[int] = None
    temperature: Optional[float] = None
    config: Optional[dict] = None


class AIModelConfigResponse(BaseModel):
    id: int
    name: str
    provider: str
    model_name: str
    base_url: Optional[str] = None
    is_default: bool = False
    is_active: bool = True
    priority: int = 0
    max_tokens: int = 4096
    temperature: float = 0.7
    config: Optional[dict] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


# ==================== AI 内容生成 ====================

class ContentGenerateRequest(BaseModel):
    content: str = Field(..., description="原始 Markdown 内容")
    style: str = Field("wechat", description="风格: wechat/blog/news")
    length: str = Field("medium", description="长度: short/medium/long")
    model: Optional[str] = Field(None, description="指定模型")
    prompt_template_name: Optional[str] = Field(None, description="Prompt 模板名称")


class ContentGenerateResponse(BaseModel):
    summary: str = ""
    key_points: list[str] = []
    titles: list[str] = []
    content: str = ""
    tags: list[str] = []
    sentiment: str = "neutral"
    suggested_cover_prompt: Optional[str] = None


# ==================== 内容安全审核 ====================

class ContentReviewRequest(BaseModel):
    content: str = Field(..., description="待审核内容")
    check_dimensions: list[str] = Field(
        default_factory=lambda: ["political", "violence", "ad", "copyright"],
        description="检测维度"
    )


class ContentReviewResponse(BaseModel):
    passed: bool = True
    result: str = "pass"  # pass / warning / reject
    confidence: float = 1.0
    details: list[dict] = []
