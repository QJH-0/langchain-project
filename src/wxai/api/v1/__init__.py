"""API v1 路由

注意：当前仅注册已实现的模块。
后续模块（blogs, categories, comments, files, health, news, pages, projects, tags, users, ai, wechat）
将在各自 Phase 完成后逐步注册。
"""

from fastapi import APIRouter

from wxai.api.v1 import workflows, search, auth

router = APIRouter()
router.include_router(auth.router, prefix="/auth", tags=["Auth"])
router.include_router(workflows.router, tags=["Workflows"])
router.include_router(search.router, tags=["Search"])

# MCP 路由需要 langchain-mcp-adapters 依赖
try:
    from wxai.api.v1 import mcp
    router.include_router(mcp.router, tags=["MCP"])
except ImportError:
    import logging
    logging.getLogger(__name__).warning(
        "MCP module not available (requires langchain-mcp-adapters). "
        "Install with: pip install langchain-mcp-adapters"
    )
