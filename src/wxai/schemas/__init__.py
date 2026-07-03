"""数据模式模块"""

from wxai.schemas.auth import (
    LoginRequest,
    LoginResponse,
    RefreshTokenRequest,
    RefreshTokenResponse,
    RegisterRequest,
)
from wxai.schemas.blog import (
    BlogCreate,
    BlogListResponse,
    BlogPublishRequest,
    BlogResponse,
    BlogUpdate,
    CategoryCreate,
    CategoryResponse,
    CategoryUpdate,
    TagCreate,
    TagResponse,
    TagUpdate,
)
from wxai.schemas.common import PageParams, PaginatedResponse
from wxai.schemas.comment import (
    CommentCreate,
    CommentListResponse,
    CommentResponse,
    CommentUpdate,
)
from wxai.schemas.file import (
    FileDeleteResponse,
    FileListResponse,
    FileResponse,
    FileUploadResponse,
    PresignedUrlResponse,
)
from wxai.schemas.health import HealthCheckResponse
from wxai.schemas.page import PageCreate, PageResponse, PageUpdate
from wxai.schemas.project import (
    ProjectCreate,
    ProjectListResponse,
    ProjectResponse,
    ProjectUpdate,
)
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
    "BlogCreate",
    "BlogUpdate",
    "BlogResponse",
    "BlogListResponse",
    "BlogPublishRequest",
    "CategoryCreate",
    "CategoryUpdate",
    "CategoryResponse",
    "TagCreate",
    "TagUpdate",
    "TagResponse",
    "ProjectCreate",
    "ProjectUpdate",
    "ProjectResponse",
    "ProjectListResponse",
    "PageCreate",
    "PageUpdate",
    "PageResponse",
    "CommentCreate",
    "CommentUpdate",
    "CommentResponse",
    "CommentListResponse",
]
