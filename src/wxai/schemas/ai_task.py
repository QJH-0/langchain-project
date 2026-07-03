"""AI 任务 Schema"""

from datetime import datetime
from typing import Optional, Dict, Any, List
from pydantic import BaseModel, Field
from enum import Enum

from wxai.models.ai_task import TaskStatus


class TaskStatusEnum(str, Enum):
    """任务状态枚举"""
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class AITaskCreate(BaseModel):
    """创建 AI 任务请求"""
    task_type: str = Field(..., min_length=1, max_length=50, description="任务类型")
    input_data: Dict[str, Any] = Field(..., description="输入数据")
    prompt_template_id: Optional[int] = Field(None, description="使用的 Prompt 模板 ID")
    model_config_id: Optional[int] = Field(None, description="使用的模型配置 ID")
    user_id: Optional[int] = Field(None, description="用户 ID")
    news_article_id: Optional[int] = Field(None, description="关联的新闻文章 ID")


class AITaskUpdate(BaseModel):
    """更新 AI 任务请求"""
    status: Optional[TaskStatusEnum] = Field(None, description="任务状态")
    output_data: Optional[Dict[str, Any]] = Field(None, description="输出数据")
    error_message: Optional[str] = Field(None, description="错误信息")
    input_tokens: Optional[int] = Field(None, gt=0, description="输入 Token 数")
    output_tokens: Optional[int] = Field(None, gt=0, description="输出 Token 数")
    total_tokens: Optional[int] = Field(None, gt=0, description="总 Token 数")
    latency_ms: Optional[float] = Field(None, gt=0, description="延迟（毫秒）")
    moderation_result: Optional[str] = Field(None, description="审核结果")
    moderation_score: Optional[float] = Field(None, ge=0.0, le=1.0, description="审核分数")
    moderation_details: Optional[Dict[str, Any]] = Field(None, description="审核详情")


class AITaskResponse(BaseModel):
    """AI 任务响应"""
    id: int
    task_type: str
    status: TaskStatusEnum
    input_data: Dict[str, Any]
    prompt_template_id: Optional[int]
    model_config_id: Optional[int]
    output_data: Optional[Dict[str, Any]]
    error_message: Optional[str]
    input_tokens: Optional[int]
    output_tokens: Optional[int]
    total_tokens: Optional[int]
    latency_ms: Optional[float]
    moderation_result: Optional[str]
    moderation_score: Optional[float]
    moderation_details: Optional[Dict[str, Any]]
    user_id: Optional[int]
    news_article_id: Optional[int]
    created_at: datetime
    updated_at: datetime
    completed_at: Optional[datetime]

    class Config:
        from_attributes = True


class NewsGenerationRequest(BaseModel):
    """新闻内容生成请求"""
    markdown_content: str = Field(..., min_length=1, description="原始 Markdown 内容")
    style_config: Optional[Dict[str, Any]] = Field(
        default_factory=lambda: {
            "tone": "neutral",
            "length": "medium",
            "audience": "general"
        },
        description="风格配置"
    )
    model_config_id: Optional[int] = Field(None, description="指定模型配置 ID")


class NewsGenerationResponse(BaseModel):
    """新闻内容生成响应"""
    task_id: int
    status: TaskStatusEnum
    result: Optional[Dict[str, Any]] = Field(None, description="生成结果")
    error: Optional[str] = Field(None, description="错误信息")


class ContentModerationRequest(BaseModel):
    """内容审核请求"""
    content: str = Field(..., min_length=1, description="待审核内容")
    content_type: str = Field(default="text", description="内容类型")


class ContentModerationResponse(BaseModel):
    """内容审核响应"""
    is_safe: bool
    result: str  # pass, warning, reject
    score: float
    categories: Dict[str, float]
    details: Optional[Dict[str, Any]] = None
