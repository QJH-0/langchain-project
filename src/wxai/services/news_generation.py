"""新闻内容生成服务"""

import time
import json
from datetime import datetime
from typing import Optional, Dict, Any
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from langchain_core.messages import HumanMessage, SystemMessage
from pydantic import ValidationError

from wxai.models.ai_task import AITask, TaskStatus
from wxai.models.prompt import PromptTemplate
from wxai.models.ai_model import AIModelConfig
from wxai.schemas.ai_task import (
    AITaskCreate,
    AITaskResponse,
    NewsGenerationRequest,
    NewsGenerationResponse,
    TaskStatusEnum,
)
from wxai.services.prompt_service import PromptTemplateService
from wxai.services.model_router import ModelRouterService


class NewsGenerationService:
    """新闻内容生成服务"""

    def __init__(self, db: AsyncSession):
        self.db = db
        self.prompt_service = PromptTemplateService(db)
        self.model_router = ModelRouterService(db)

    async def generate_news(
        self,
        request: NewsGenerationRequest,
        user_id: Optional[int] = None,
        news_article_id: Optional[int] = None,
    ) -> NewsGenerationResponse:
        """生成新闻内容"""
        # 获取或使用默认的 Prompt 模板
        prompt_template = await self.prompt_service.get_template_by_name("news_generation")
        if not prompt_template:
            # 如果没有找到模板，使用内置模板
            system_prompt = self._get_default_system_prompt()
            user_prompt = self._get_default_user_prompt()
        else:
            # 渲染模板
            render_result = await self.prompt_service.render_template(
                template_id=prompt_template.id,
                variables={
                    "markdown_content": request.markdown_content,
                    "style_config": request.style_config,
                }
            )
            if not render_result.rendered:
                return NewsGenerationResponse(
                    task_id=0,
                    status=TaskStatusEnum.FAILED,
                    error=f"模板渲染失败: {render_result.errors}"
                )
            system_prompt = render_result.system_prompt
            user_prompt = render_result.user_prompt

        # 获取模型（带熔断器检查）
        model_config_id = request.model_config_id
        exclude_ids = []
        
        # 尝试获取指定模型或主模型
        if model_config_id:
            model = await self.model_router.get_model_by_id(model_config_id)
            if not model:
                # 模型不可用，尝试备用模型
                model = await self.model_router.get_fallback_model(exclude_ids=[model_config_id])
                if model:
                    exclude_ids.append(model_config_id)
        else:
            model = await self.model_router.get_primary_model()
        
        # 如果主模型不可用，尝试备用模型
        if not model:
            model = await self.model_router.get_fallback_model(exclude_ids=exclude_ids)
        
        if not model:
            return NewsGenerationResponse(
                task_id=0,
                status=TaskStatusEnum.FAILED,
                error="没有可用的模型"
            )

        # 创建任务记录
        task = AITask(
            task_type="news_generation",
            status=TaskStatus.PROCESSING,
            input_data={
                "markdown_content": request.markdown_content,
                "style_config": request.style_config,
            },
            user_id=user_id,
            news_article_id=news_article_id,
        )
        self.db.add(task)
        await self.db.commit()
        await self.db.refresh(task)

        try:
            # 调用模型生成内容
            start_time = time.time()
            
            messages = []
            if system_prompt:
                messages.append(SystemMessage(content=system_prompt))
            messages.append(HumanMessage(content=user_prompt))
            
            response = await model.ainvoke(messages)
            content = response.content
            
            latency_ms = (time.time() - start_time) * 1000

            # 解析 JSON 输出
            try:
                # 尝试从响应中提取 JSON
                if isinstance(content, str):
                    # 查找 JSON 块
                    start_idx = content.find("{")
                    end_idx = content.rfind("}") + 1
                    if start_idx != -1 and end_idx > start_idx:
                        json_str = content[start_idx:end_idx]
                        result = json.loads(json_str)
                    else:
                        # 如果没有找到 JSON，将整个内容作为正文
                        result = {
                            "summary": content[:200],
                            "key_points": [],
                            "titles": ["生成的标题"],
                            "content": content,
                            "tags": [],
                            "sentiment": "neutral",
                            "suggested_cover_prompt": "",
                        }
                else:
                    result = content
            except json.JSONDecodeError:
                # JSON 解析失败，使用默认结构
                result = {
                    "summary": str(content)[:200],
                    "key_points": [],
                    "titles": ["生成的标题"],
                    "content": str(content),
                    "tags": [],
                    "sentiment": "neutral",
                    "suggested_cover_prompt": "",
                }

            # 更新任务状态
            task.status = TaskStatus.COMPLETED
            task.output_data = result
            task.completed_at = datetime.now()
            task.latency_ms = latency_ms
            
            # 估算 Token 数（简单估算）
            task.input_tokens = len(user_prompt) // 4
            task.output_tokens = len(str(content)) // 4
            task.total_tokens = task.input_tokens + task.output_tokens

            await self.db.commit()

            # 记录模型使用情况
            if model_config_id:
                await self.model_router.record_usage(
                    config_id=model_config_id,
                    input_tokens=task.input_tokens,
                    output_tokens=task.output_tokens,
                    latency_ms=latency_ms,
                    success=True,
                )

            return NewsGenerationResponse(
                task_id=task.id,
                status=TaskStatusEnum.COMPLETED,
                result=result
            )
        except Exception as e:
            # 更新任务状态为失败
            task.status = TaskStatus.FAILED
            task.error_message = str(e)
            task.completed_at = datetime.now()
            await self.db.commit()

            # 记录失败
            if model_config_id:
                await self.model_router.record_usage(
                    config_id=model_config_id,
                    input_tokens=0,
                    output_tokens=0,
                    latency_ms=0,
                    success=False,
                )

            return NewsGenerationResponse(
                task_id=task.id,
                status=TaskStatusEnum.FAILED,
                error=str(e)
            )

    def _get_default_system_prompt(self) -> str:
        """获取默认系统提示词"""
        return """你是一个专业的新闻内容编辑，擅长将原始新闻素材转换为适合微信公众号发布的优质文章。

你的任务：
1. 提取核心观点和关键信息
2. 生成吸引人的标题（提供3个选项）
3. 撰写流畅、有深度的正文
4. 提炼摘要（200字以内）
5. 提取相关标签
6. 分析情感倾向
7. 生成封面图提示词

输出格式要求：
必须以 JSON 格式输出，包含以下字段：
{
  "summary": "200字以内的摘要",
  "key_points": ["核心观点1", "核心观点2", "核心观点3"],
  "titles": ["标题1", "标题2", "标题3"],
  "content": "完整正文（Markdown格式）",
  "tags": ["标签1", "标签2"],
  "sentiment": "positive|neutral|negative",
  "suggested_cover_prompt": "封面图生成提示词"
}"""

    def _get_default_user_prompt(self, markdown_content: str, style_config: Dict[str, Any]) -> str:
        """获取默认用户提示词"""
        tone = style_config.get("tone", "neutral")
        length = style_config.get("length", "medium")
        audience = style_config.get("audience", "general")

        return f"""请根据以下原始新闻内容，生成适合微信公众号发布的文章。

原始内容：
{markdown_content}

风格配置：
- 语气：{tone}
- 长度：{length} (short/medium/long)
- 受众：{audience}

请严格按照系统提示词要求的 JSON 格式输出。"""

    async def get_task_status(self, task_id: int) -> Optional[AITaskResponse]:
        """获取任务状态"""
        result = await self.db.execute(
            select(AITask).where(AITask.id == task_id)
        )
        task = result.scalar_one_or_none()
        if not task:
            return None
        return AITaskResponse.model_validate(task)

    async def list_tasks(
        self,
        user_id: Optional[int] = None,
        status: Optional[TaskStatusEnum] = None,
        task_type: Optional[str] = None,
        skip: int = 0,
        limit: int = 100,
    ) -> list[AITaskResponse]:
        """列出任务"""
        query = select(AITask)
        
        if user_id:
            query = query.where(AITask.user_id == user_id)
        if status:
            query = query.where(AITask.status == TaskStatus(status.value))
        if task_type:
            query = query.where(AITask.task_type == task_type)
        
        query = query.order_by(AITask.created_at.desc()).offset(skip).limit(limit)
        
        result = await self.db.execute(query)
        tasks = result.scalars().all()
        return [AITaskResponse.model_validate(t) for t in tasks]
