"""微信发布模型"""

from datetime import datetime
from enum import Enum
from typing import TYPE_CHECKING
from uuid import uuid4

from sqlalchemy import Boolean, DateTime, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from wxai.db.session import Base

if TYPE_CHECKING:
    pass


class DraftStatus(str, Enum):
    """草稿状态枚举"""
    DRAFT = "draft"  # 草稿
    PENDING_REVIEW = "pending_review"  # 待审核
    APPROVED = "approved"  # 已审核
    PUBLISHED = "published"  # 已发布
    FAILED = "failed"  # 发布失败
    SCHEDULED = "scheduled"  # 定时发布


class WeChatAccount(Base):
    """微信公众号账号配置"""

    __tablename__ = "wechat_accounts"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    name: Mapped[str] = mapped_column(String(100), nullable=False)  # 账号名称
    app_id: Mapped[str] = mapped_column(String(100), unique=True, nullable=False, index=True)  # 微信 AppID
    app_secret: Mapped[str] = mapped_column(String(200), nullable=False)  # 微信 AppSecret（加密存储）
    author: Mapped[str] = mapped_column(String(50), nullable=True)  # 默认作者名
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)  # 是否启用
    access_token: Mapped[str | None] = mapped_column(String(500), nullable=True)  # Access Token 缓存
    token_expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)  # Token 过期时间
    last_sync_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)  # 最后同步时间
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(),
        onupdate=lambda: datetime.now(),
        nullable=False,
    )


class WeChatDraft(Base):
    """微信草稿记录"""

    __tablename__ = "wechat_drafts"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    account_id: Mapped[str] = mapped_column(String(36), nullable=False, index=True)  # 关联账号 ID
    wechat_media_id: Mapped[str | None] = mapped_column(String(100), nullable=True, index=True)  # 微信 media_id
    title: Mapped[str] = mapped_column(String(200), nullable=False)  # 标题
    author: Mapped[str] = mapped_column(String(50), nullable=True)  # 作者
    digest: Mapped[str] = mapped_column(String(500), nullable=True)  # 摘要
    content: Mapped[str] = mapped_column(Text, nullable=False)  # HTML 内容
    cover_image_url: Mapped[str | None] = mapped_column(String(500), nullable=True)  # 封面图 URL
    thumb_media_id: Mapped[str | None] = mapped_column(String(100), nullable=True)  # 封面图 media_id
    show_cover_pic: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)  # 是否显示封面
    status: Mapped[DraftStatus] = mapped_column(String(20), default=DraftStatus.DRAFT, nullable=False, index=True)
    publish_time: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)  # 发布时间
    scheduled_time: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True, index=True)  # 定时发布时间
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)  # 错误信息
    retry_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)  # 重试次数
    metadata: Mapped[dict | None] = mapped_column(JSON, nullable=True)  # 元数据（主题、标签等）
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(),
        onupdate=lambda: datetime.now(),
        nullable=False,
    )
