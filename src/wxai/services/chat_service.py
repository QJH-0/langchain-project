"""聊天服务 - 会话管理和AI对话"""

import asyncio
import json
import uuid
from datetime import datetime, timedelta, timezone
from typing import List, Dict, Any, Optional, AsyncGenerator
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, desc, func
from sqlalchemy.orm import selectinload
import structlog

from wxai.models.search import SearchSession, ChatMessage
from wxai.models.quota import QuotaUsage
from wxai.schemas.search import (
    ChatSessionCreate,
    ChatSessionUpdate,
    ChatMessageCreate,
    ChatRequest,
)
from wxai.services.search_service import es_service
from wxai.services.ai_service import ai_service
from wxai.core.config import settings

logger = structlog.get_logger(__name__)

# 使用 UTC 时间
utc_now = lambda: datetime.now(timezone.utc)
utc_today_start = lambda: datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)


class QuotaManager:
    """额度管理器 - Redis 缓存 + 数据库持久化"""

    def __init__(self, redis_client, db: AsyncSession):
        self.redis = redis_client
        self.db = db
        self._redis_available = True

    async def check_redis_available(self) -> bool:
        """检查Redis是否可用"""
        try:
            await self.redis.ping()
            self._redis_available = True
            return True
        except Exception as e:
            logger.warning("Redis not available", error=str(e))
            self._redis_available = False
            return False

    async def get_daily_quota(self, user_id: str, role: str) -> int:
        """获取用户每日额度"""
        # 根据角色返回不同的额度
        role_quotas = {
            "admin": 10000,
            "user": 1000,
            "guest": 100
        }
        return role_quotas.get(role, 100)

    async def get_daily_usage(self, user_id: str) -> int:
        """获取用户今日使用量"""
        today = utc_today_start()
        
        # 先尝试从 Redis 获取
        if await self.check_redis_available():
            try:
                today_str = today.strftime("%Y-%m-%d")
                key = f"quota:{user_id}:{today_str}"
                usage = await self.redis.get(key)
                if usage:
                    return int(usage)
            except Exception as e:
                logger.warning("Failed to get usage from Redis", error=str(e))

        # Redis 不可用或未命中，从数据库获取
        try:
            result = await self.db.execute(
                select(func.sum(QuotaUsage.tokens_used)).where(
                    and_(
                        QuotaUsage.user_id == user_id,
                        QuotaUsage.usage_date == today
                    )
                )
            )
            total = result.scalar() or 0
            
            # 回写 Redis
            if await self.check_redis_available():
                try:
                    today_str = today.strftime("%Y-%m-%d")
                    key = f"quota:{user_id}:{today_str}"
                    await self.redis.set(key, total, ex=86400)  # 缓存 24 小时
                except Exception as e:
                    logger.warning("Failed to cache usage to Redis", error=str(e))
            
            return total
        except Exception as e:
            logger.error("Failed to get daily usage from database", error=str(e))
            return 0

    async def increment_usage(self, user_id: str, role: str, tokens: int = 1) -> int:
        """增加使用量"""
        today = utc_today_start()
        today_str = today.strftime("%Y-%m-%d")
        
        # 先更新 Redis
        if await self.check_redis_available():
            try:
                key = f"quota:{user_id}:{today_str}"
                new_usage = await self.redis.incrby(key, tokens)
                # 设置过期时间到明天 UTC 0 点
                tomorrow = (utc_now() + timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)
                ttl = int((tomorrow - utc_now()).total_seconds())
                await self.redis.expire(key, ttl)
            except Exception as e:
                logger.warning("Failed to increment usage in Redis", error=str(e))
        
        # 异步更新数据库
        try:
            # 查找今日记录
            result = await self.db.execute(
                select(QuotaUsage).where(
                    and_(
                        QuotaUsage.user_id == user_id,
                        QuotaUsage.usage_date == today
                    )
                )
            )
            quota_record = result.scalar_one_or_none()
            
            if quota_record:
                quota_record.tokens_used += tokens
                quota_record.request_count += 1
                quota_record.updated_at = utc_now()
            else:
                quota_record = QuotaUsage(
                    user_id=user_id,
                    role=role,
                    tokens_used=tokens,
                    request_count=1,
                    usage_date=today
                )
                self.db.add(quota_record)
            
            await self.db.commit()
        except Exception as e:
            logger.error("Failed to increment usage in database", error=str(e))
            await self.db.rollback()
        
        # 返回当前使用量
        return await self.get_daily_usage(user_id)

    async def check_quota(self, user_id: str, role: str, tokens: int = 1) -> bool:
        """检查额度是否足够"""
        quota = await self.get_daily_quota(user_id, role)
        usage = await self.get_daily_usage(user_id)
        return usage + tokens <= quota


class ChatService:
    """聊天服务"""

    def __init__(self, db: AsyncSession, redis_client):
        self.db = db
        self.redis = redis_client
        self.quota_manager = QuotaManager(redis_client, db)

    async def create_session(
        self,
        user_id: Optional[str],
        session_data: ChatSessionCreate
    ) -> SearchSession:
        """创建聊天会话"""
        session = SearchSession(
            user_id=user_id,
            session_id=str(uuid.uuid4()),
            title=session_data.title or "新对话",
            total_messages=0,
            total_tokens=0,
            is_active=True
        )
        self.db.add(session)
        await self.db.commit()
        await self.db.refresh(session)
        logger.info("Chat session created", session_id=session.session_id, user_id=user_id)
        return session

    async def get_session(self, session_id: str) -> Optional[SearchSession]:
        """获取聊天会话"""
        result = await self.db.execute(
            select(SearchSession).where(
                and_(
                    SearchSession.session_id == session_id,
                    SearchSession.is_deleted == False
                )
            )
        )
        return result.scalar_one_or_none()

    async def list_sessions(
        self,
        user_id: Optional[str],
        page: int = 1,
        page_size: int = 20
    ) -> tuple[List[SearchSession], int]:
        """列出聊天会话"""
        # 构建基础查询条件
        conditions = [SearchSession.is_deleted == False]
        if user_id:
            conditions.append(SearchSession.user_id == user_id)

        # 获取总数（使用独立的 count 查询）
        count_query = select(func.count()).select_from(SearchSession).where(*conditions)
        total_result = await self.db.execute(count_query)
        total = total_result.scalar()

        # 获取分页数据
        query = select(SearchSession).where(*conditions)
        query = query.order_by(desc(SearchSession.last_message_at))
        query = query.offset((page - 1) * page_size).limit(page_size)
        result = await self.db.execute(query)
        sessions = result.scalars().all()

        return sessions, total

    async def update_session(
        self,
        session_id: str,
        session_data: ChatSessionUpdate
    ) -> Optional[SearchSession]:
        """更新聊天会话"""
        session = await self.get_session(session_id)
        if not session:
            return None

        if session_data.title is not None:
            session.title = session_data.title
        if session_data.is_active is not None:
            session.is_active = session_data.is_active

        session.updated_at = utc_now()
        await self.db.commit()
        await self.db.refresh(session)
        return session

    async def delete_session(self, session_id: str) -> bool:
        """删除聊天会话（软删除）"""
        session = await self.get_session(session_id)
        if not session:
            return False

        session.is_deleted = True
        session.is_active = False
        session.updated_at = utc_now()
        await self.db.commit()
        logger.info("Chat session deleted", session_id=session_id)
        return True

    async def add_message(
        self,
        session_id: str,
        message_data: ChatMessageCreate,
        search_results: Optional[Dict[str, Any]] = None,
        token_usage: Optional[Dict[str, int]] = None
    ) -> ChatMessage:
        """添加聊天消息"""
        session = await self.get_session(session_id)
        if not session:
            raise ValueError("Session not found")

        message = ChatMessage(
            session_id=session.id,
            role=message_data.role,
            content=message_data.content,
            search_results=search_results,
            sources=search_results.get("sources") if search_results else None,
            prompt_tokens=token_usage.get("prompt_tokens") if token_usage else None,
            completion_tokens=token_usage.get("completion_tokens") if token_usage else None,
            total_tokens=token_usage.get("total_tokens") if token_usage else None,
            created_at=utc_now()
        )
        self.db.add(message)

        # 更新会话统计
        session.total_messages += 1
        if token_usage:
            session.total_tokens += token_usage.get("total_tokens", 0)
        session.last_message_at = utc_now()
        session.updated_at = utc_now()

        await self.db.commit()
        await self.db.refresh(message)
        return message

    async def get_messages(
        self,
        session_id: str,
        limit: int = 100
    ) -> List[ChatMessage]:
        """获取聊天消息历史"""
        session = await self.get_session(session_id)
        if not session:
            return []

        result = await self.db.execute(
            select(ChatMessage)
            .where(ChatMessage.session_id == session.id)
            .order_by(ChatMessage.created_at)
            .limit(limit)
        )
        return result.scalars().all()

    async def chat_stream(
        self,
        user_id: Optional[str],
        user_role: str,
        chat_request: ChatRequest
    ) -> AsyncGenerator[Dict[str, Any], None]:
        """流式聊天"""
        # 内容安全检查
        moderation_result = await ai_service.moderate_content(chat_request.message)
        if not moderation_result["is_safe"]:
            yield {
                "type": "error",
                "error": f"输入内容包含不当信息: {', '.join(moderation_result['categories'])}"
            }
            return

        # 检查额度
        if user_id:
            has_quota = await self.quota_manager.check_quota(user_id, user_role)
            if not has_quota:
                yield {
                    "type": "error",
                    "error": "今日额度已用完，请明天再试"
                }
                return

        # 获取或创建会话
        session = None
        if chat_request.session_id:
            session = await self.get_session(chat_request.session_id)

        if not session:
            session = await self.create_session(
                user_id,
                ChatSessionCreate(title=chat_request.message[:50])
            )

        # 添加用户消息
        user_message = await self.add_message(
            session.session_id,
            ChatMessageCreate(role="user", content=chat_request.message)
        )

        # RAG检索
        search_results = None
        if chat_request.use_rag:
            try:
                await es_service.initialize()
                index_names = ["blogs", "projects", "news"]
                results, total = await es_service.hybrid_search(
                    index_names=index_names,
                    query=chat_request.message,
                    k=chat_request.rag_top_k
                )
                search_results = {
                    "results": results,
                    "total": total
                }
                yield {
                    "type": "search_result",
                    "search_results": results
                }
            except Exception as e:
                logger.error("RAG search failed", error=str(e))

        # 获取历史消息
        messages = await self.get_messages(session.session_id, limit=10)
        history = [
            {"role": msg.role, "content": msg.content}
            for msg in messages
        ]

        # 调用 AI 服务生成回复
        response_text = ""
        token_usage = None

        try:
            async for chunk in ai_service.chat(
                messages=history,
                model=chat_request.model,
                stream=chat_request.stream
            ):
                if chunk["type"] == "content":
                    response_text += chunk["content"]
                    yield chunk
                elif chunk["type"] == "token_usage":
                    token_usage = chunk["token_usage"]
        except Exception as e:
            logger.error("AI chat failed", error=str(e))
            yield {
                "type": "error",
                "error": f"AI 服务调用失败: {str(e)}"
            }
            return

        # 添加助手消息
        if not token_usage:
            token_usage = {
                "prompt_tokens": len(chat_request.message),
                "completion_tokens": len(response_text),
                "total_tokens": len(chat_request.message) + len(response_text)
            }

        await self.add_message(
            session.session_id,
            ChatMessageCreate(role="assistant", content=response_text),
            search_results=search_results,
            token_usage=token_usage
        )

        # 更新额度
        if user_id:
            await self.quota_manager.increment_usage(user_id, token_usage["total_tokens"])

        # 发送结束信号
        yield {
            "type": "done",
            "token_usage": token_usage
        }

    async def get_session_stats(self, session_id: str) -> Dict[str, Any]:
        """获取会话统计信息"""
        session = await self.get_session(session_id)
        if not session:
            return {}

        messages = await self.get_messages(session_id)
        
        return {
            "session_id": session.session_id,
            "total_messages": session.total_messages,
            "total_tokens": session.total_tokens,
            "created_at": session.created_at.isoformat(),
            "last_message_at": session.last_message_at.isoformat() if session.last_message_at else None,
            "messages_count": len(messages)
        }
