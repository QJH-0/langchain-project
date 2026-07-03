"""通用响应 Schema"""

from typing import Any, Generic, TypeVar
from pydantic import BaseModel, Field

T = TypeVar("T")


class SuccessResponse(BaseModel, Generic[T]):
    """成功响应"""
    success: bool = Field(default=True, description="请求是否成功")
    data: T = Field(..., description="响应数据")
    request_id: str = Field(..., description="请求 ID")


class ErrorResponse(BaseModel):
    """错误响应"""
    success: bool = Field(default=False, description="请求是否成功")
    error: dict[str, Any] = Field(..., description="错误信息")
    request_id: str = Field(..., description="请求 ID")


class PaginationMeta(BaseModel):
    """分页元数据"""
    page: int = Field(..., description="当前页码")
    page_size: int = Field(..., description="每页数量")
    total: int = Field(..., description="总记录数")
    total_pages: int = Field(..., description="总页数")


class PaginatedResponse(BaseModel, Generic[T]):
    """分页响应"""
    success: bool = Field(default=True, description="请求是否成功")
    data: list[T] = Field(..., description="响应数据列表")
    meta: PaginationMeta = Field(..., description="分页元数据")
    request_id: str = Field(..., description="请求 ID")
