"""搜索与对话相关Schema"""

from datetime import datetime
from typing import Optional, List, Dict, Any, Literal
from pydantic import BaseModel, Field, field_validator


# ==================== 搜索相关Schema ====================

class SearchRequest(BaseModel):
    """搜索请求"""
    query: str = Field(..., min_length=1, max_length=500, description="搜索查询")
    content_types: Optional[List[Literal["blog", "project", "news"]]] = Field(
        default=None, description="内容类型筛选"
    )
    page: int = Field(default=1, ge=1, description="页码")
    page_size: int = Field(default=10, ge=1, le=100, description="每页数量")
    sort_by: Literal["relevance", "date", "popularity"] = Field(
        default="relevance", description="排序方式"
    )
    date_from: Optional[datetime] = Field(default=None, description="起始日期")
    date_to: Optional[datetime] = Field(default=None, description="结束日期")
    use_vector: bool = Field(default=True, description="是否使用向量搜索")
    hybrid_weight: float = Field(default=0.5, ge=0, le=1, description="混合搜索权重（0=纯BM25，1=纯向量）")


class SearchResultItem(BaseModel):
    """搜索结果项"""
    id: str = Field(..., description="内容ID")
    content_type: str = Field(..., description="内容类型")
    title: str = Field(..., description="标题")
    content: str = Field(..., description="内容摘要")
    url: Optional[str] = Field(default=None, description="链接")
    author: Optional[str] = Field(default=None, description="作者")
    category: Optional[str] = Field(default=None, description="分类")
    tags: Optional[List[str]] = Field(default=None, description="标签")
    created_at: datetime = Field(..., description="创建时间")
    score: float = Field(..., description="相关性得分")
    highlight: Optional[Dict[str, List[str]]] = Field(default=None, description="高亮片段")


class SearchResponse(BaseModel):
    """搜索响应"""
    total: int = Field(..., description="总结果数")
    page: int = Field(..., description="当前页码")
    page_size: int = Field(..., description="每页数量")
    results: List[SearchResultItem] = Field(..., description="搜索结果")
    search_time_ms: float = Field(..., description="搜索耗时（毫秒）")
    query: str = Field(..., description="原始查询")
    used_vector: bool = Field(..., description="是否使用了向量搜索")
    hybrid_weight: float = Field(..., description="混合搜索权重")


class SearchSuggestionRequest(BaseModel):
    """搜索建议请求"""
    prefix: str = Field(..., min_length=1, max_length=100, description="前缀")
    limit: int = Field(default=10, ge=1, le=50, description="返回数量")


class SearchSuggestionItem(BaseModel):
    """搜索建议项"""
    keyword: str = Field(..., description="关键词")
    category: Optional[str] = Field(default=None, description="分类")
    search_count: int = Field(..., description="搜索次数")


class SearchSuggestionResponse(BaseModel):
    """搜索建议响应"""
    suggestions: List[SearchSuggestionItem] = Field(..., description="建议列表")


# ==================== 对话相关Schema ====================

class ChatMessageCreate(BaseModel):
    """聊天消息创建"""
    role: Literal["user", "assistant", "system"] = Field(..., description="角色")
    content: str = Field(..., min_length=1, max_length=10000, description="消息内容")
    session_id: Optional[str] = Field(default=None, description="会话ID（可选，不传则创建新会话）")


class ChatMessageResponse(BaseModel):
    """聊天消息响应"""
    id: int = Field(..., description="消息ID")
    session_id: int = Field(..., description="会话ID")
    role: str = Field(..., description="角色")
    content: str = Field(..., description="消息内容")
    search_results: Optional[Dict[str, Any]] = Field(default=None, description="RAG检索结果")
    sources: Optional[List[str]] = Field(default=None, description="引用来源")
    prompt_tokens: Optional[int] = Field(default=None, description="Prompt Token数")
    completion_tokens: Optional[int] = Field(default=None, description="Completion Token数")
    total_tokens: Optional[int] = Field(default=None, description="总Token数")
    model: Optional[str] = Field(default=None, description="使用的模型")
    created_at: datetime = Field(..., description="创建时间")


class ChatSessionCreate(BaseModel):
    """聊天会话创建"""
    title: Optional[str] = Field(default=None, max_length=200, description="会话标题")


class ChatSessionUpdate(BaseModel):
    """聊天会话更新"""
    title: Optional[str] = Field(default=None, max_length=200, description="会话标题")
    is_active: Optional[bool] = Field(default=None, description="是否活跃")


class ChatSessionResponse(BaseModel):
    """聊天会话响应"""
    id: int = Field(..., description="会话ID")
    session_id: str = Field(..., description="会话UUID")
    user_id: Optional[str] = Field(default=None, description="用户ID")
    title: Optional[str] = Field(default=None, description="会话标题")
    total_messages: int = Field(..., description="总消息数")
    total_tokens: int = Field(..., description="总Token数")
    is_active: bool = Field(..., description="是否活跃")
    created_at: datetime = Field(..., description="创建时间")
    updated_at: datetime = Field(..., description="更新时间")
    last_message_at: Optional[datetime] = Field(default=None, description="最后消息时间")


class ChatSessionListResponse(BaseModel):
    """聊天会话列表响应"""
    total: int = Field(..., description="总数")
    page: int = Field(..., description="当前页码")
    page_size: int = Field(..., description="每页数量")
    sessions: List[ChatSessionResponse] = Field(..., description="会话列表")


class ChatHistoryResponse(BaseModel):
    """聊天历史响应"""
    session_id: int = Field(..., description="会话ID")
    messages: List[ChatMessageResponse] = Field(..., description="消息列表")


class ChatRequest(BaseModel):
    """聊天请求"""
    message: str = Field(..., min_length=1, max_length=10000, description="用户消息")
    session_id: Optional[str] = Field(default=None, description="会话ID（不传则创建新会话）")
    model: Optional[str] = Field(default=None, description="指定模型")
    use_rag: bool = Field(default=True, description="是否使用RAG检索")
    rag_top_k: int = Field(default=5, ge=1, le=20, description="RAG检索数量")
    stream: bool = Field(default=True, description="是否流式输出")


class ChatStreamChunk(BaseModel):
    """聊天流式响应块"""
    type: Literal["content", "search_result", "sources", "error", "done"] = Field(..., description="块类型")
    content: Optional[str] = Field(default=None, description="内容块")
    search_results: Optional[List[SearchResultItem]] = Field(default=None, description="检索结果")
    sources: Optional[List[str]] = Field(default=None, description="引用来源")
    error: Optional[str] = Field(default=None, description="错误信息")
    token_usage: Optional[Dict[str, int]] = Field(default=None, description="Token使用统计")


# ==================== 索引管理相关Schema ====================

class IndexCreateRequest(BaseModel):
    """索引创建请求"""
    content_type: Literal["blog", "project", "news"] = Field(..., description="内容类型")
    content_ids: List[str] = Field(..., min_length=1, max_length=1000, description="内容ID列表")
    force_reindex: bool = Field(default=False, description="是否强制重新索引")


class IndexStatusResponse(BaseModel):
    """索引状态响应"""
    index_name: str = Field(..., description="索引名称")
    content_type: str = Field(..., description="内容类型")
    total_count: int = Field(..., description="总数")
    indexed_count: int = Field(..., description="已索引数")
    vectorized_count: int = Field(..., description="已向量化数")
    error_count: int = Field(..., description="错误数")
    last_updated: Optional[datetime] = Field(default=None, description="最后更新时间")


class IndexStatsResponse(BaseModel):
    """索引统计响应"""
    blogs: IndexStatusResponse = Field(..., description="博客索引状态")
    projects: IndexStatusResponse = Field(..., description="项目索引状态")
    news: IndexStatusResponse = Field(..., description="新闻索引状态")
