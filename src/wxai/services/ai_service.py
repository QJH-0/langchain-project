"""AI 服务 - 提供对话和内容审核功能"""

import asyncio
from typing import Dict, Any, Optional, AsyncGenerator
from langchain_openai import ChatOpenAI
from langchain_anthropic import ChatAnthropic
from langchain_core.messages import HumanMessage, SystemMessage, AIMessage
from langchain_core.prompts import ChatPromptTemplate
import structlog

try:
    from ollama import Client as OllamaClient
    OLLAMA_AVAILABLE = True
except ImportError:
    OLLAMA_AVAILABLE = False

from wxai.core.config import settings

logger = structlog.get_logger(__name__)


class AIService:
    """AI 服务 - 使用 LangChain 集成多个 AI 模型"""

    def __init__(self):
        self._initialized = False
        self._chat_model = None
        self._moderation_model = None
        self._ollama_client = None
        self._use_ollama = False

    async def initialize(self):
        """初始化 AI 服务"""
        if self._initialized:
            return

        # 初始化对话模型
        if settings.OLLAMA_BASE_URL and settings.OLLAMA_API_KEY and OLLAMA_AVAILABLE:
            # 使用 Ollama 云端 API
            self._ollama_client = OllamaClient(
                host=settings.OLLAMA_BASE_URL,
                headers={'Authorization': f'Bearer {settings.OLLAMA_API_KEY.get_secret_value()}'}
            )
            self._use_ollama = True
            logger.info("Initialized Ollama cloud API client", base_url=settings.OLLAMA_BASE_URL)
        elif settings.OPENAI_API_KEY:
            self._chat_model = ChatOpenAI(
                model=settings.DEFAULT_MODEL or "gpt-3.5-turbo",
                api_key=settings.OPENAI_API_KEY.get_secret_value() if settings.OPENAI_API_KEY else None,
                temperature=0.7,
                streaming=True
            )
            logger.info("Initialized OpenAI chat model")
        elif settings.ANTHROPIC_API_KEY:
            self._chat_model = ChatAnthropic(
                model=settings.DEFAULT_MODEL or "claude-3-sonnet-20240229",
                api_key=settings.ANTHROPIC_API_KEY.get_secret_value() if settings.ANTHROPIC_API_KEY else None,
                temperature=0.7,
                max_tokens=4096
            )
            logger.info("Initialized Anthropic chat model")
        else:
            logger.warning("No AI API key configured, using mock responses")

        # 初始化审核模型（使用相同的模型）
        self._moderation_model = self._chat_model

        self._initialized = True
        logger.info("AI service initialized")

    def _get_chat_model(self, model: Optional[str] = None):
        """获取指定的聊天模型"""
        if settings.OLLAMA_BASE_URL and settings.OLLAMA_API_KEY:
            # 使用 Ollama 云端 API
            return ChatOpenAI(
                model=model or settings.OLLAMA_MODEL or settings.DEFAULT_MODEL or "llama3",
                base_url=settings.OLLAMA_BASE_URL,
                api_key=settings.OLLAMA_API_KEY.get_secret_value() if settings.OLLAMA_API_KEY else None,
                temperature=0.7
            )
        elif model and model.startswith("gpt"):
            if settings.OPENAI_API_KEY:
                return ChatOpenAI(
                    model=model,
                    api_key=settings.OPENAI_API_KEY.get_secret_value() if settings.OPENAI_API_KEY else None,
                    temperature=0.7
                )
        elif model and model.startswith("claude"):
            if settings.ANTHROPIC_API_KEY:
                return ChatAnthropic(
                    model=model,
                    api_key=settings.ANTHROPIC_API_KEY.get_secret_value() if settings.ANTHROPIC_API_KEY else None,
                    temperature=0.7
                )
        
        return self._chat_model

    async def chat(
        self,
        messages: list[Dict[str, str]],
        model: Optional[str] = None,
        stream: bool = False
    ) -> AsyncGenerator[Dict[str, Any], None]:
        """
        AI 对话

        Args:
            messages: 消息历史列表，格式为 [{"role": "user", "content": "..."}]
            model: 指定模型
            stream: 是否流式输出

        Yields:
            包含 type 和 content 的字典
        """
        await self.initialize()

        # 使用 Ollama 云端 API
        if self._use_ollama and self._ollama_client:
            try:
                ollama_messages = []
                for msg in messages:
                    ollama_messages.append({
                        'role': msg['role'],
                        'content': msg['content']
                    })

                ollama_model = model or settings.OLLAMA_MODEL or "llama3"

                if stream:
                    # 流式输出
                    response = self._ollama_client.chat(
                        model=ollama_model,
                        messages=ollama_messages,
                        stream=True
                    )
                    for chunk in response:
                        if chunk.get('message', {}).get('content'):
                            yield {
                                "type": "content",
                                "content": chunk['message']['content']
                            }
                else:
                    # 非流式输出
                    response = self._ollama_client.chat(
                        model=ollama_model,
                        messages=ollama_messages,
                        stream=False
                    )
                    yield {
                        "type": "content",
                        "content": response['message']['content']
                    }

                # 返回 token 使用情况
                yield {
                    "type": "token_usage",
                    "token_usage": {
                        "prompt_tokens": sum(len(msg.get('content', '')) for msg in messages),
                        "completion_tokens": 100,  # 估算值
                        "total_tokens": sum(len(msg.get('content', '')) for msg in messages) + 100
                    }
                }
                return

            except Exception as e:
                logger.error("Ollama chat failed", error=str(e))
                yield {
                    "type": "error",
                    "error": str(e)
                }
                return

        # 使用 LangChain 模型
        if not self._chat_model:
            # 降级为模拟响应
            logger.warning("No chat model available, using mock response")
            async for chunk in self._mock_chat_response(messages, stream):
                yield chunk
            return

        try:
            # 转换消息格式
            langchain_messages = []
            for msg in messages:
                if msg["role"] == "system":
                    langchain_messages.append(SystemMessage(content=msg["content"]))
                elif msg["role"] == "user":
                    langchain_messages.append(HumanMessage(content=msg["content"]))
                elif msg["role"] == "assistant":
                    langchain_messages.append(AIMessage(content=msg["content"]))

            # 获取模型
            chat_model = self._get_chat_model(model)

            if stream:
                # 流式输出
                async for chunk in chat_model.astream(langchain_messages):
                    if chunk.content:
                        yield {
                            "type": "content",
                            "content": chunk.content
                        }
            else:
                # 非流式输出
                response = await chat_model.ainvoke(langchain_messages)
                yield {
                    "type": "content",
                    "content": response.content
                }

            # 返回 token 使用情况
            yield {
                "type": "token_usage",
                "token_usage": {
                    "prompt_tokens": len(str(langchain_messages)),
                    "completion_tokens": 100,  # 估算值
                    "total_tokens": len(str(langchain_messages)) + 100
                }
            }

        except Exception as e:
            logger.error("AI chat failed", error=str(e))
            yield {
                "type": "error",
                "error": str(e)
            }

    async def _mock_chat_response(
        self,
        messages: list[Dict[str, str]],
        stream: bool = False
    ) -> AsyncGenerator[Dict[str, Any], None]:
        """模拟聊天响应（降级方案）"""
        response_text = "AI 服务未配置，请设置 OPENAI_API_KEY 或 ANTHROPIC_API_KEY。"
        
        if stream:
            for i in range(0, len(response_text), 10):
                chunk = response_text[i:i+10]
                yield {"type": "content", "content": chunk}
                await asyncio.sleep(0.02)
        else:
            yield {"type": "content", "content": response_text}

        yield {
            "type": "token_usage",
            "token_usage": {
                "prompt_tokens": sum(len(msg.get("content", "")) for msg in messages),
                "completion_tokens": len(response_text),
                "total_tokens": sum(len(msg.get("content", "")) for msg in messages) + len(response_text)
            }
        }

    async def moderate_content(self, content: str) -> Dict[str, Any]:
        """
        内容审核 - 使用 AI 模型进行内容安全检查

        Args:
            content: 待审核的内容

        Returns:
            包含 is_safe 和 categories 的字典
        """
        await self.initialize()

        if not self._moderation_model:
            # 降级为关键词过滤
            logger.warning("No moderation model available, using keyword filter")
            return await self._keyword_moderation(content)

        try:
            # 使用 AI 模型进行内容审核
            moderation_prompt = ChatPromptTemplate.from_messages([
                ("system", """你是一个内容安全审核专家。请分析以下内容是否包含不安全信息。

不安全类别包括：
- 暴力或恐怖主义
- 色情或成人内容
- 赌博或毒品
- 自杀或自残
- 诈骗或欺诈
- 仇恨言论或歧视

请以 JSON 格式返回结果：
{
    "is_safe": true/false,
    "categories": ["类别1", "类别2"],
    "confidence": 0.0-1.0,
    "reasoning": "原因说明"
}"""),
                ("user", "内容：{content}")
            ])

            chain = moderation_prompt | self._moderation_model
            result = await chain.ainvoke({"content": content})

            # 解析结果（简化处理）
            result_text = result.content if hasattr(result, 'content') else str(result)
            
            # 简单解析（实际应该使用 JSON 解析）
            is_safe = "unsafe" not in result_text.lower()
            categories = []
            if not is_safe:
                if "暴力" in result_text or "恐怖" in result_text:
                    categories.append("暴力恐怖")
                if "色情" in result_text:
                    categories.append("色情")
                if "赌博" in result_text or "毒品" in result_text:
                    categories.append("赌博毒品")
                if "自杀" in result_text or "自残" in result_text:
                    categories.append("自杀自残")
                if "诈骗" in result_text:
                    categories.append("诈骗")

            return {
                "is_safe": is_safe,
                "categories": categories,
                "confidence": 0.8 if is_safe else 0.9,
                "reasoning": result_text[:200] if result_text else "AI审核"
            }

        except Exception as e:
            logger.error("AI moderation failed, falling back to keyword filter", error=str(e))
            return await self._keyword_moderation(content)

    async def _keyword_moderation(self, content: str) -> Dict[str, Any]:
        """关键词过滤（降级方案）"""
        unsafe_keywords = [
            "暴力", "恐怖", "色情", "赌博", "毒品",
            "自杀", "自残", "诈骗", "黑客", "攻击"
        ]

        content_lower = content.lower()
        detected_categories = []

        for keyword in unsafe_keywords:
            if keyword in content_lower:
                detected_categories.append(keyword)
                logger.warning("Unsafe content detected", keyword=keyword)

        return {
            "is_safe": len(detected_categories) == 0,
            "categories": detected_categories,
            "confidence": 0.9 if detected_categories else 0.1,
            "reasoning": "关键词过滤"
        }


# 全局 AI 服务实例
ai_service = AIService()
