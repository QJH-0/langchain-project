"""数据模式模块"""

from wxai.schemas.auth import (
    LoginRequest,
    LoginResponse,
    RefreshTokenRequest,
    RefreshTokenResponse,
    RegisterRequest,
)
from wxai.schemas.common import PageParams, PaginatedResponse
from wxai.schemas.file import (
    FileDeleteResponse,
    FileListResponse,
    FileResponse,
    FileUploadResponse,
    PresignedUrlResponse,
)
from wxai.schemas.health import HealthCheckResponse
from wxai.schemas.user import (
    PermissionResponse,
    RoleResponse,
    UserCreate,
    UserResponse,
    UserUpdate,
    UserWithRolesResponse,
)

__all__ = [
    "HealthCheckResponse",
    "PageParams",
    "PaginatedResponse",
    "RegisterRequest",
    "LoginRequest",
    "LoginResponse",
    "RefreshTokenRequest",
    "RefreshTokenResponse",
    "UserCreate",
    "UserResponse",
    "UserUpdate",
    "UserWithRolesResponse",
    "RoleResponse",
    "PermissionResponse",
    "FileUploadResponse",
    "FileResponse",
    "FileListResponse",
    "PresignedUrlResponse",
    "FileDeleteResponse",
]
