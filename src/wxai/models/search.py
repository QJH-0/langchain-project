"""搜索与对话相关模型"""

from datetime import datetime
from typing import Optional
from sqlalchemy import String, Text, Integer, Float, Boolean, DateTime, JSON, ForeignKey, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from wxai.db.session import Base


class SearchSession(Base):
    """搜索会话表"""

    __tablename__ = "search_sessions"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    user_id: Mapped[Optional[str]] = mapped_column(String(36), comment="用户ID（未登录为空）")
    session_id: Mapped[str] = mapped_column(String(100), nullable=False, comment="会话ID")
    
    # 会话信息
    title: Mapped[Optional[str]] = mapped_column(String(200), comment="会话标题（自动生成或用户设置）")
    
    # 统计信息
    total_messages: Mapped[int] = mapped_column(Integer, default=0, comment="总消息数")
    total_tokens: Mapped[int] = mapped_column(Integer, default=0, comment="总Token数")
    
    # 状态
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, comment="是否活跃")
    is_deleted: Mapped[bool] = mapped_column(Boolean, default=False, comment="是否删除（软删除）")
    
    # 时间戳
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now(), comment="创建时间")
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=func.now(), onupdate=func.now(), comment="更新时间"
    )
    last_message_at: Mapped[Optional[datetime]] = mapped_column(DateTime, comment="最后消息时间")

    # 关系
    messages: Mapped[list["ChatMessage"]] = relationship(
        "ChatMessage", back_populates="session", cascade="all, delete-orphan"
    )

    __table_args__ = (
        Index("idx_search_session_user_id", "user_id"),
        Index("idx_search_session_session_id", "session_id", unique=True),
        Index("idx_search_session_is_active", "is_active"),
        Index("idx_search_session_created_at", "created_at"),
    )


class ChatMessage(Base):
    """聊天消息表"""

    __tablename__ = "chat_messages"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    session_id: Mapped[int] = mapped_column(
        ForeignKey("search_sessions.id", ondelete="CASCADE"), nullable=False, comment="会话ID"
    )
    
    # 消息信息
    role: Mapped[str] = mapped_column(String(20), nullable=False, comment="角色：user/assistant/system")
    content: Mapped[str] = mapped_column(Text, nullable=False, comment="消息内容")
    
    # RAG 相关
    search_results: Mapped[Optional[dict]] = mapped_column(JSON, comment="RAG检索结果")
    sources: Mapped[Optional[list]] = mapped_column(JSON, comment="引用来源")
    
    # Token 统计
    prompt_tokens: Mapped[Optional[int]] = mapped_column(Integer, comment="Prompt Token数")
    completion_tokens: Mapped[Optional[int]] = mapped_column(Integer, comment="Completion Token数")
    total_tokens: Mapped[Optional[int]] = mapped_column(Integer, comment="总Token数")
    
    # 模型信息
    model: Mapped[Optional[str]] = mapped_column(String(50), comment="使用的模型")
    
    # 时间戳
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now(), comment="创建时间")

    # 关系
    session: Mapped["SearchSession"] = relationship("SearchSession", back_populates="messages")

    __table_args__ = (
        Index("idx_chat_message_session_id", "session_id"),
        Index("idx_chat_message_role", "role"),
        Index("idx_chat_message_created_at", "created_at"),
    )


class SearchIndex(Base):
    """搜索索引记录表（用于跟踪索引状态）"""

    __tablename__ = "search_indices"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    
    # 索引信息
    index_name: Mapped[str] = mapped_column(String(100), nullable=False, comment="ES索引名称")
    content_type: Mapped[str] = mapped_column(
        String(50), nullable=False, comment="内容类型：blog/project/news"
    )
    content_id: Mapped[str] = mapped_column(String(36), nullable=False, comment="内容ID")
    
    # 索引状态
    is_indexed: Mapped[bool] = mapped_column(Boolean, default=False, comment="是否已索引")
    index_error: Mapped[Optional[str]] = mapped_column(Text, comment="索引错误信息")
    
    # 向量状态
    is_vectorized: Mapped[bool] = mapped_column(Boolean, default=False, comment="是否已向量化")
    vector_error: Mapped[Optional[str]] = mapped_column(Text, comment="向量化错误信息")
    
    # 时间戳
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now(), comment="创建时间")
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=func.now(), onupdate=func.now(), comment="更新时间"
    )
    indexed_at: Mapped[Optional[datetime]] = mapped_column(DateTime, comment="索引时间")
    vectorized_at: Mapped[Optional[datetime]] = mapped_column(DateTime, comment="向量化时间")

    __table_args__ = (
        Index("idx_search_index_content", "content_type", "content_id", unique=True),
        Index("idx_search_index_is_indexed", "is_indexed"),
        Index("idx_search_index_is_vectorized", "is_vectorized"),
    )


class SearchSuggestion(Base):
    """搜索建议表（热门搜索、自动补全）"""

    __tablename__ = "search_suggestions"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    
    # 建议内容
    keyword: Mapped[str] = mapped_column(String(200), nullable=False, comment="关键词")
    category: Mapped[Optional[str]] = mapped_column(String(50), comment="分类")
    
    # 统计信息
    search_count: Mapped[int] = mapped_column(Integer, default=0, comment="搜索次数")
    click_count: Mapped[int] = mapped_column(Integer, default=0, comment="点击次数")
    
    # 来源
    source: Mapped[str] = mapped_column(
        String(50), default="user", comment="来源：user/admin/auto"
    )
    
    # 状态
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, comment="是否启用")
    
    # 时间戳
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now(), comment="创建时间")
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=func.now(), onupdate=func.now(), comment="更新时间"
    )
    last_searched_at: Mapped[Optional[datetime]] = mapped_column(DateTime, comment="最后搜索时间")

    __table_args__ = (
        Index("idx_search_suggestion_keyword", "keyword"),
        Index("idx_search_suggestion_category", "category"),
        Index("idx_search_suggestion_search_count", "search_count"),
        Index("idx_search_suggestion_is_active", "is_active"),
    )
