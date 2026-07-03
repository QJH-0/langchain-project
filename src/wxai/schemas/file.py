"""文件管理相关 Schema"""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class FileBase(BaseModel):
    """文件基础信息"""
    filename: str = Field(..., min_length=1, max_length=255, description="文件名")
    file_type: str = Field(..., description="文件类型: image, document, video, etc.")


class FileUploadResponse(BaseModel):
    """文件上传响应"""
    id: str
    filename: str
    original_filename: str
    file_size: int
    mime_type: str
    file_type: str
    file_url: str
    thumbnail_url: str | None = None
    width: int | None = None
    height: int | None = None
    created_at: datetime

    class Config:
        from_attributes = True


class FileResponse(BaseModel):
    """文件响应"""
    id: str
    filename: str
    original_filename: str
    file_size: int
    mime_type: str
    file_type: str
    file_hash: str
    storage_type: str
    width: int | None = None
    height: int | None = None
    thumbnail_url: str | None = None
    metadata: dict | None = None
    uploaded_by: str | None = None
    download_count: int
    last_accessed_at: datetime | None = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class FileListResponse(BaseModel):
    """文件列表响应"""
    items: list[FileResponse]
    total: int
    page: int
    page_size: int
    total_pages: int


class PresignedUrlResponse(BaseModel):
    """预签名 URL 响应"""
    file_id: str
    filename: str
    url: str
    expires_at: datetime


class FileDeleteResponse(BaseModel):
    """文件删除响应"""
    id: str
    filename: str
    deleted: bool
