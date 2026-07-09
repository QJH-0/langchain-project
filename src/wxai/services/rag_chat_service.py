"""RAG 对话服务 - 使用 LangGraph 编排"""

import asyncio
from datetime import datetime
from typing import Dict, Any, Optional, TypedDict, Annotated, Literal
from langchain_core.messages import HumanMessage, SystemMessage, AIMessage
from langchain_core.runnables import RunnableConfig
from langgraph.graph import END, StateGraph, START
from langgraph.prebuilt import ToolNode
from langgraph.managed import RemainingSteps
import structlog

from wxai.services.ai_service import ai_service
from wxai.services.search_service import es_service
from wxai.core.config import settings

logger = structlog.get_logger(__name__)


class ContextCompressor:
    """上下文压缩器"""

    def __init__(self, max_messages: int = 10, max_tokens: int = 4000):
        self.max_messages = max_messages
        self.max_tokens = max_tokens

    def compress_messages(self, messages: list) -> list:
        """
        压缩消息列表

        Args:
            messages: 消息列表

        Returns:
            压缩后的消息列表
        """
        if not messages:
            return messages

        # 保留系统消息
        system_messages = [m for m in messages if isinstance(m, SystemMessage)]
        other_messages = [m for m in messages if not isinstance(m, SystemMessage)]

        # 按消息数量限制
        if len(other_messages) > self.max_messages:
            # 保留最近的 N 条消息
            other_messages = other_messages[-self.max_messages:]
            logger.info("Compressed messages by count", original=len(messages), compressed=len(system_messages) + len(other_messages))

        # 按token数量限制（简化估算）
        total_tokens = sum(len(str(m.content)) for m in other_messages)
        if total_tokens > self.max_tokens:
            # 移除最旧的消息直到满足token限制
            while total_tokens > self.max_tokens and len(other_messages) > 2:
                removed = other_messages.pop(0)
                total_tokens -= len(str(removed.content))
            logger.info("Compressed messages by tokens", original_tokens=total_tokens + len(str(other_messages[0].content)) if other_messages else 0, compressed_tokens=total_tokens)

        return system_messages + other_messages


class ChatState(TypedDict, total=False):
    """对话状态"""
    messages: list
    search_results: Optional[list]
    safety_check: Optional[Dict[str, Any]]
    remaining_steps: RemainingSteps


class RAGChatService:
    """RAG 对话服务 - 使用 LangGraph 编排"""

    def __init__(self):
        self._graph = None
        self._initialized = False
        self._context_compressor = ContextCompressor(max_messages=10, max_tokens=4000)

    async def initialize(self):
        """初始化 LangGraph"""
        if self._initialized:
            return

        # 初始化 ES 服务
        await es_service.initialize()
        
        # 初始化 AI 服务
        await ai_service.initialize()

        # 构建 LangGraph
        self._graph = self._build_graph()
        self._initialized = True
        logger.info("RAG Chat service initialized")

    def _build_graph(self) -> StateGraph:
        """构建对话流程图"""
        graph = StateGraph(ChatState)

        # 添加节点
        graph.add_node("safety_check", self._safety_check_node)
        graph.add_node("search", self._search_node)
        graph.add_node("chat", self._chat_node)
        graph.add_node("block_unsafe", self._block_unsafe_node)

        # 设置入口
        graph.add_edge(START, "safety_check")

        # 安全检查条件边
        graph.add_conditional_edges(
            "safety_check",
            self._check_safety,
            {"safe": "search", "unsafe": "block_unsafe"}
        )

        # 搜索后进入对话
        graph.add_edge("search", "chat")

        # 对话后结束
        graph.add_edge("chat", END)

        # 阻止不安全内容后结束
        graph.add_edge("block_unsafe", END)

        return graph.compile()

    async def _safety_check_node(self, state: ChatState, config: RunnableConfig) -> ChatState:
        """安全检查节点"""
        messages = state["messages"]
        
        # 获取最后一条用户消息
        last_message = messages[-1] if messages else None
        if not last_message or not isinstance(last_message, HumanMessage):
            return {"safety_check": {"is_safe": True}}

        content = last_message.content
        
        # 调用内容审核
        safety_result = await ai_service.moderate_content(content)
        
        logger.info("Safety check completed", is_safe=safety_result["is_safe"])
        
        return {"safety_check": safety_result}

    def _check_safety(self, state: ChatState) -> Literal["safe", "unsafe"]:
        """检查安全状态"""
        safety_check = state.get("safety_check", {})
        if safety_check.get("is_safe", True):
            return "safe"
        return "unsafe"

    async def _search_node(self, state: ChatState, config: RunnableConfig) -> ChatState:
        """搜索节点 - RAG 检索"""
        messages = state["messages"]
        
        # 获取最后一条用户消息
        last_message = messages[-1] if messages else None
        if not last_message or not isinstance(last_message, HumanMessage):
            return {"search_results": []}

        query = last_message.content
        
        try:
            # 执行混合搜索
            search_results_raw, total = await es_service.hybrid_search(
                index_names=["blogs", "projects"],
                query=query,
                k=5
            )
            
            logger.info("Search completed", results_count=len(search_results_raw))
            
            return {"search_results": search_results_raw}
            
        except Exception as e:
            logger.error("Search failed", error=str(e))
            return {"search_results": []}

    async def _chat_node(self, state: ChatState, config: RunnableConfig) -> ChatState:
        """对话节点 - AI 回复"""
        messages = state["messages"]
        search_results = state.get("search_results", [])
        
        # 构建系统提示词
        system_prompt = self._build_system_prompt(search_results)
        
        # 添加系统消息
        messages_with_system = [SystemMessage(content=system_prompt)] + messages
        
        # 转换为 LangChain 消息格式
        langchain_messages = []
        for msg in messages_with_system:
            if isinstance(msg, SystemMessage):
                langchain_messages.append(msg)
            elif isinstance(msg, HumanMessage):
                langchain_messages.append(msg)
            elif isinstance(msg, AIMessage):
                langchain_messages.append(msg)
        
        try:
            # 调用 AI 服务
            response_chunks = []
            async for chunk in ai_service.chat(
                messages=[{"role": m.type, "content": m.content} for m in langchain_messages],
                stream=False
            ):
                if chunk.get("type") == "content":
                    response_chunks.append(chunk["content"])
            
            response_content = "".join(response_chunks)
            
            # 添加 AI 回复到消息列表
            messages.append(AIMessage(content=response_content))
            
            logger.info("Chat completed", response_length=len(response_content))
            
            return {"messages": messages}
            
        except Exception as e:
            logger.error("Chat failed", error=str(e))
            error_message = AIMessage(content=f"抱歉，AI 服务暂时不可用：{str(e)}")
            messages.append(error_message)
            return {"messages": messages}

    def _build_system_prompt(self, search_results: list) -> str:
        """构建系统提示词"""
        current_date = datetime.now().strftime("%Y年%m月%d日")
        
        prompt = f"""你是 WXAI 智能内容平台的 AI 助手，今天是 {current_date}。

你的职责是帮助用户查询和理解平台上的内容，包括博客文章、项目文档等。

"""
        
        if search_results:
            prompt += "以下是相关的搜索结果，请参考这些信息回答用户问题：\n\n"
            for i, result in enumerate(search_results[:3], 1):
                prompt += f"{i}. {result.get('title', '无标题')}\n"
                prompt += f"   {result.get('content', '')[:200]}...\n\n"
            prompt += "请基于以上搜索结果回答用户问题，如果搜索结果中没有相关信息，请如实告知。\n\n"
        else:
            prompt += "当前没有找到相关的搜索结果。请基于你的知识回答用户问题。\n\n"
        
        prompt += """注意事项：
- 回答要简洁明了，重点突出
- 如果搜索结果中有链接，请在回答中引用
- 不要编造不存在的信息
- 如果不确定答案，请诚实告知
"""
        
        return prompt

    async def _block_unsafe_node(self, state: ChatState, config: RunnableConfig) -> ChatState:
        """阻止不安全内容节点"""
        safety_check = state.get("safety_check", {})
        categories = safety_check.get("categories", [])
        
        error_message = f"抱歉，您的内容包含不安全信息：{', '.join(categories)}。请重新输入。"
        
        messages = state["messages"]
        messages.append(AIMessage(content=error_message))
        
        logger.warning("Unsafe content blocked", categories=categories)
        
        return {"messages": messages}

    async def chat(
        self,
        messages: list[Dict[str, str]],
        stream: bool = False
    ) -> AsyncGenerator[Dict[str, Any], None]:
        """
        对话入口

        Args:
            messages: 消息历史
            stream: 是否流式输出

        Yields:
            响应块
        """
        await self.initialize()

        if not self._graph:
            logger.error("Graph not initialized")
            yield {"type": "error", "error": "服务未初始化"}
            return

        try:
            # 转换为 LangChain 消息格式
            langchain_messages = []
            for msg in messages:
                if msg["role"] == "user":
                    langchain_messages.append(HumanMessage(content=msg["content"]))
                elif msg["role"] == "assistant":
                    langchain_messages.append(AIMessage(content=msg["content"]))
                elif msg["role"] == "system":
                    langchain_messages.append(SystemMessage(content=msg["content"]))

            # 应用上下文压缩
            compressed_messages = self._context_compressor.compress_messages(langchain_messages)
            
            if len(compressed_messages) < len(langchain_messages):
                logger.info("Context compressed", original=len(langchain_messages), compressed=len(compressed_messages))

            # 构建初始状态
            state = {"messages": compressed_messages}

            # 执行图
            final_state = await self._graph.ainvoke(state)

            # 提取最后的 AI 回复
            final_messages = final_state["messages"]
            last_message = final_messages[-1] if final_messages else None

            if last_message and isinstance(last_message, AIMessage):
                if stream:
                    # 流式输出
                    content = last_message.content
                    for i in range(0, len(content), 10):
                        chunk = content[i:i+10]
                        yield {"type": "content", "content": chunk}
                        await asyncio.sleep(0.02)
                else:
                    yield {"type": "content", "content": last_message.content}

                # 返回 token 使用情况
                yield {
                    "type": "token_usage",
                    "token_usage": {
                        "prompt_tokens": len(str(compressed_messages)),
                        "completion_tokens": len(last_message.content),
                        "total_tokens": len(str(compressed_messages)) + len(last_message.content)
                    }
                }

        except Exception as e:
            logger.error("Chat execution failed", error=str(e))
            yield {"type": "error", "error": str(e)}


# 全局 RAG 对话服务实例
rag_chat_service = RAGChatService()
