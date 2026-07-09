"""搜索与对话API路由"""

import time
import uuid
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
import structlog

from wxai.core.config import settings, get_redis_client
from wxai.db.session import async_session
from wxai.schemas.search import (
    SearchRequest,
    SearchResponse,
    SearchResultItem,
    SearchSuggestionRequest,
    SearchSuggestionResponse,
    SearchSuggestionItem,
    ChatRequest,
    ChatSessionCreate,
    ChatSessionUpdate,
    ChatSessionResponse,
    ChatSessionListResponse,
    ChatHistoryResponse,
    IndexCreateRequest,
    IndexStatusResponse,
    IndexStatsResponse,
)
from wxai.services.search_service import es_service
from wxai.services.chat_service import ChatService
from wxai.core.dependencies import get_current_user_optional

logger = structlog.get_logger(__name__)

router = APIRouter(prefix="/search", tags=["搜索与对话"])


# ==================== 搜索相关API ====================


@router.get("", response_model=SearchResponse)
async def search_get(
    query: str = Query(..., min_length=1, max_length=500),
    type: Optional[str] = Query(None, description="内容类型: blog, project, news, all"),
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100),
    current_user: Optional[dict] = Depends(get_current_user_optional),
):
    """全文搜索（GET 方式，兼容前端调用）"""
    # 将 type 映射为 content_types
    content_types = None
    if type and type != "all":
        content_types = [t.strip() for t in type.split(",") if t.strip() in ("blog", "project", "news")]

    request = SearchRequest(
        query=query,
        content_types=content_types,
        page=page,
        page_size=page_size,
    )
    return await _do_search(request)


@router.post("/query", response_model=SearchResponse)
async def search(
    request: SearchRequest,
    current_user: Optional[dict] = Depends(get_current_user_optional)
):
    """全文搜索（POST 方式）"""
    return await _do_search(request)


async def _do_search(request: SearchRequest):
    """搜索核心逻辑"""
    start_time = time.time()
    
    try:
        await es_service.initialize()
        
        # 确定要搜索的索引
        index_names = []
        if request.content_types is None:
            index_names = ["blogs", "projects", "news"]
        else:
            if "blog" in request.content_types:
                index_names.append("blogs")
            if "project" in request.content_types:
                index_names.append("projects")
            if "news" in request.content_types:
                index_names.append("news")
        
        if not index_names:
            raise HTTPException(status_code=400, detail="必须指定至少一种内容类型")
        
        # 构建过滤条件
        filters = {}
        if request.date_from or request.date_to:
            filters["created_at"] = {}
            if request.date_from:
                filters["created_at"]["gte"] = request.date_from.isoformat()
            if request.date_to:
                filters["created_at"]["lte"] = request.date_to.isoformat()
        
        # 构建排序
        sort = None
        if request.sort_by == "date":
            sort = [{"created_at": "desc"}]
        elif request.sort_by == "popularity":
            sort = [{"view_count": "desc"}]
        
        # 执行搜索
        if request.use_vector:
            results, total = await es_service.hybrid_search(
                index_names=index_names,
                query=request.query,
                filters=filters,
                sort=sort,
                page=request.page,
                page_size=request.page_size,
                vector_weight=request.hybrid_weight
            )
        else:
            results, total = await es_service.full_text_search(
                index_names=index_names,
                query=request.query,
                filters=filters,
                sort=sort,
                page=request.page,
                page_size=request.page_size
            )
        
        # 转换结果
        search_results = []
        for result in results:
            search_results.append(SearchResultItem(
                id=result.get("id", ""),
                content_type=result.get("content_type", ""),
                title=result.get("title", ""),
                content=result.get("content", ""),
                url=result.get("url"),
                author=result.get("author"),
                category=result.get("category"),
                tags=result.get("tags"),
                created_at=result.get("created_at"),
                score=result.get("_score", 0.0),
                highlight=result.get("highlight")
            ))
        
        search_time_ms = (time.time() - start_time) * 1000
        
        return SearchResponse(
            total=total,
            page=request.page,
            page_size=request.page_size,
            results=search_results,
            search_time_ms=search_time_ms,
            query=request.query,
            used_vector=request.use_vector,
            hybrid_weight=request.hybrid_weight
        )
        
    except Exception as e:
        logger.error("Search failed", error=str(e))
        raise HTTPException(status_code=500, detail=f"搜索失败: {str(e)}")


@router.get("/suggestions", response_model=SearchSuggestionResponse)
async def get_search_suggestions(
    query: Optional[str] = Query(None, min_length=1, max_length=100, description="搜索关键词（前端传参）"),
    prefix: Optional[str] = Query(None, min_length=1, max_length=100, description="前缀"),
    limit: int = Query(10, ge=1, le=50)
):
    """获取搜索建议

    同时接受 query 和 prefix 参数，优先使用 query（兼容前端调用）。
    """
    keyword = query or prefix
    if not keyword:
        raise HTTPException(status_code=400, detail="必须提供 query 或 prefix 参数")

    try:
        await es_service.initialize()
        suggestions = await es_service.get_suggestions(keyword, limit)
        
        return SearchSuggestionResponse(
            suggestions=[
                SearchSuggestionItem(keyword=s, search_count=0)
                for s in suggestions
            ]
        )
    except Exception as e:
        logger.error("Get suggestions failed", error=str(e))
        raise HTTPException(status_code=500, detail=f"获取建议失败: {str(e)}")


# ==================== 对话相关API ====================

@router.post("/chat/stream")
async def chat_stream(
    request: ChatRequest,
    current_user: Optional[dict] = Depends(get_current_user_optional)
):
    """流式聊天"""
    async def generate():
        try:
            async with async_session() as db:
                # 使用全局 Redis 连接池
                redis_client = await get_redis_client()
                
                chat_service = ChatService(db, redis_client)
                
                user_id = current_user.get("id") if current_user else None
                user_role = current_user.get("role", "guest") if current_user else "guest"
                
                async for chunk in chat_service.chat_stream(user_id, user_role, request):
                    yield f"data: {chunk.json()}\n\n"
                
        except Exception as e:
            logger.error("Chat stream failed", error=str(e))
            import json as _json
            yield f"data: {_json.dumps({'type': 'error', 'error': str(e)})}\n\n"
    
    return StreamingResponse(generate(), media_type="text/event-stream")


@router.get("/sessions", response_model=ChatSessionListResponse)
async def list_chat_sessions(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    current_user: Optional[dict] = Depends(get_current_user_optional)
):
    """列出聊天会话"""
    async with async_session() as db:
        chat_service = ChatService(db, None)
        
        user_id = current_user.get("id") if current_user else None
        sessions, total = await chat_service.list_sessions(user_id, page, page_size)
        
        return ChatSessionListResponse(
            total=total,
            page=page,
            page_size=page_size,
            sessions=[
                ChatSessionResponse(
                    id=session.id,
                    session_id=session.session_id,
                    user_id=session.user_id,
                    title=session.title,
                    total_messages=session.total_messages,
                    total_tokens=session.total_tokens,
                    is_active=session.is_active,
                    created_at=session.created_at,
                    updated_at=session.updated_at,
                    last_message_at=session.last_message_at
                )
                for session in sessions
            ]
        )


@router.get("/sessions/{session_id}", response_model=ChatSessionResponse)
async def get_chat_session(
    session_id: str,
    current_user: Optional[dict] = Depends(get_current_user_optional)
):
    """获取聊天会话详情"""
    async with async_session() as db:
        chat_service = ChatService(db, None)
        
        session = await chat_service.get_session(session_id)
        if not session:
            raise HTTPException(status_code=404, detail="会话不存在")
        
        return ChatSessionResponse(
            id=session.id,
            session_id=session.session_id,
            user_id=session.user_id,
            title=session.title,
            total_messages=session.total_messages,
            total_tokens=session.total_tokens,
            is_active=session.is_active,
            created_at=session.created_at,
            updated_at=session.updated_at,
            last_message_at=session.last_message_at
        )


@router.post("/sessions", response_model=ChatSessionResponse)
async def create_chat_session(
    session_data: ChatSessionCreate,
    current_user: Optional[dict] = Depends(get_current_user_optional)
):
    """创建聊天会话"""
    async with async_session() as db:
        chat_service = ChatService(db, None)
        
        user_id = current_user.get("id") if current_user else None
        session = await chat_service.create_session(user_id, session_data)
        
        return ChatSessionResponse(
            id=session.id,
            session_id=session.session_id,
            user_id=session.user_id,
            title=session.title,
            total_messages=session.total_messages,
            total_tokens=session.total_tokens,
            is_active=session.is_active,
            created_at=session.created_at,
            updated_at=session.updated_at,
            last_message_at=session.last_message_at
        )


@router.put("/sessions/{session_id}", response_model=ChatSessionResponse)
async def update_chat_session(
    session_id: str,
    session_data: ChatSessionUpdate,
    current_user: Optional[dict] = Depends(get_current_user_optional)
):
    """更新聊天会话"""
    async with async_session() as db:
        chat_service = ChatService(db, None)
        
        session = await chat_service.update_session(session_id, session_data)
        if not session:
            raise HTTPException(status_code=404, detail="会话不存在")
        
        return ChatSessionResponse(
            id=session.id,
            session_id=session.session_id,
            user_id=session.user_id,
            title=session.title,
            total_messages=session.total_messages,
            total_tokens=session.total_tokens,
            is_active=session.is_active,
            created_at=session.created_at,
            updated_at=session.updated_at,
            last_message_at=session.last_message_at
        )


@router.delete("/sessions/{session_id}")
async def delete_chat_session(
    session_id: str,
    current_user: Optional[dict] = Depends(get_current_user_optional)
):
    """删除聊天会话"""
    async with async_session() as db:
        chat_service = ChatService(db, None)
        
        success = await chat_service.delete_session(session_id)
        if not success:
            raise HTTPException(status_code=404, detail="会话不存在")
    
    return {"message": "会话已删除"}


@router.get("/sessions/{session_id}/history", response_model=ChatHistoryResponse)
async def get_chat_history(
    session_id: str,
    current_user: Optional[dict] = Depends(get_current_user_optional)
):
    """获取聊天历史"""
    async with async_session() as db:
        chat_service = ChatService(db, None)
        
        session = await chat_service.get_session(session_id)
        if not session:
            raise HTTPException(status_code=404, detail="会话不存在")
        
        messages = await chat_service.get_messages(session_id)
        
        return ChatHistoryResponse(
            session_id=session.id,
            messages=[
                {
                    "id": msg.id,
                    "session_id": msg.session_id,
                    "role": msg.role,
                    "content": msg.content,
                    "search_results": msg.search_results,
                    "sources": msg.sources,
                    "prompt_tokens": msg.prompt_tokens,
                    "completion_tokens": msg.completion_tokens,
                    "total_tokens": msg.total_tokens,
                    "model": msg.model,
                    "created_at": msg.created_at
                }
                for msg in messages
            ]
        )


# ==================== 索引管理API ====================

@router.post("/index/rebuild")
async def rebuild_index(request: IndexCreateRequest):
    """重建索引"""
    try:
        await es_service.initialize()
        
        # 确保索引存在
        if request.content_type == "blog":
            await es_service.create_blog_index()
            index_name = "blogs"
        elif request.content_type == "project":
            await es_service.create_project_index()
            index_name = "projects"
        elif request.content_type == "news":
            await es_service.create_news_index()
            index_name = "news"
        else:
            raise HTTPException(status_code=400, detail="无效的内容类型")
        
        # 这里应该从数据库获取数据并索引
        # 简化处理，实际需要实现数据提取逻辑
        
        return {"message": f"索引重建任务已启动: {index_name}", "content_ids": request.content_ids}
        
    except Exception as e:
        logger.error("Rebuild index failed", error=str(e))
        raise HTTPException(status_code=500, detail=f"索引重建失败: {str(e)}")


@router.get("/index/stats", response_model=IndexStatsResponse)
async def get_index_stats():
    """获取索引统计"""
    try:
        await es_service.initialize()
        
        # 获取各索引的文档数量
        blogs_count = await es_service.client.count(index="blogs")
        projects_count = await es_service.client.count(index="projects")
        news_count = await es_service.client.count(index="news")
        
        return IndexStatsResponse(
            blogs=IndexStatusResponse(
                index_name="blogs",
                content_type="blog",
                total_count=blogs_count["count"],
                indexed_count=blogs_count["count"],
                vectorized_count=blogs_count["count"],
                error_count=0
            ),
            projects=IndexStatusResponse(
                index_name="projects",
                content_type="project",
                total_count=projects_count["count"],
                indexed_count=projects_count["count"],
                vectorized_count=projects_count["count"],
                error_count=0
            ),
            news=IndexStatusResponse(
                index_name="news",
                content_type="news",
                total_count=news_count["count"],
                indexed_count=news_count["count"],
                vectorized_count=news_count["count"],
                error_count=0
            )
        )
        
    except Exception as e:
        logger.error("Get index stats failed", error=str(e))
        raise HTTPException(status_code=500, detail=f"获取索引统计失败: {str(e)}")
