"""微信发布 Schema"""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class WeChatAccountBase(BaseModel):
    """微信账号基础 Schema"""
    name: str = Field(..., description="账号名称")
    app_id: str = Field(..., description="微信 AppID")
    app_secret: str = Field(..., description="微信 AppSecret")
    author: str | None = Field(None, description="默认作者名")


class WeChatAccountCreate(WeChatAccountBase):
    """创建微信账号"""
    pass


class WeChatAccountUpdate(BaseModel):
    """更新微信账号"""
    name: str | None = None
    app_secret: str | None = None
    author: str | None = None
    is_active: bool | None = None


class WeChatAccountResponse(WeChatAccountBase):
    """微信账号响应"""
    id: str
    is_active: bool
    last_sync_at: datetime | None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class WeChatDraftBase(BaseModel):
    """微信草稿基础 Schema"""
    title: str = Field(..., description="标题")
    content: str = Field(..., description="内容（Markdown 或 HTML）")
    author: str | None = Field(None, description="作者")
    digest: str | None = Field(None, description="摘要")
    cover_image_url: str | None = Field(None, description="封面图 URL")
    theme: str = Field("default", description="主题")
    content_type: str = Field("markdown", description="内容类型（markdown 或 html）")


class WeChatDraftCreate(WeChatDraftBase):
    """创建草稿"""
    account_id: str = Field(..., description="微信账号 ID")


class WeChatDraftUpdate(BaseModel):
    """更新草稿"""
    title: str | None = None
    content: str | None = None
    author: str | None = None
    digest: str | None = None


class WeChatDraftResponse(WeChatDraftBase):
    """草稿响应"""
    id: str
    account_id: str
    wechat_media_id: str | None
    thumb_media_id: str | None
    show_cover_pic: bool
    status: str
    publish_time: datetime | None
    scheduled_time: datetime | None
    error_message: str | None
    retry_count: int
    metadata: dict[str, Any] | None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class WeChatPublishRequest(BaseModel):
    """发布请求"""
    draft_id: str = Field(..., description="草稿 ID")


class WeChatScheduleRequest(BaseModel):
    """定时发布请求"""
    draft_id: str = Field(..., description="草稿 ID")
    scheduled_time: datetime = Field(..., description="计划发布时间")


class WeChatSyncRequest(BaseModel):
    """同步请求"""
    account_id: str = Field(..., description="微信账号 ID")


class WeChatDraftListResponse(BaseModel):
    """草稿列表响应"""
    drafts: list[WeChatDraftResponse]
    total: int
    offset: int
    limit: int
