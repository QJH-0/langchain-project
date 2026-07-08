"""统一 API 响应格式"""

from typing import Any, Generic, TypeVar, Optional
from pydantic import BaseModel, Field

T = TypeVar("T")


class ResponseModel(BaseModel, Generic[T]):
    """统一响应格式"""
    
    code: int = Field(default=200, description="状态码")
    message: str = Field(default="success", description="响应消息")
    data: Optional[T] = Field(default=None, description="响应数据")
    
    class Config:
        json_schema_extra = {
            "example": {
                "code": 200,
                "message": "success",
                "data": None
            }
        }


class SuccessResponse(ResponseModel[T]):
    """成功响应"""
    
    code: int = Field(default=200, description="状态码")
    message: str = Field(default="success", description="响应消息")


class ErrorResponse(ResponseModel[T]):
    """错误响应"""
    
    code: int = Field(default=500, description="错误码")
    message: str = Field(default="error", description="错误消息")


def success(data: Any = None, message: str = "success", code: int = 200) -> dict:
    """构建成功响应"""
    return {
        "code": code,
        "message": message,
        "data": data
    }


def error(message: str = "error", code: int = 500, data: Any = None) -> dict:
    """构建错误响应"""
    return {
        "code": code,
        "message": message,
        "data": data
    }
