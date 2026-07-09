"""API v1 路由

注册所有已实现的 API 模块。
注意：微信发布功能暂时不实现，只做内容爬取和文章生成。
"""

from fastapi import APIRouter

from wxai.api.v1 import (
    auth,
    blogs,
    projects,
    categories,
    tags,
    news,
    ai,
    workflows,
    search,
)

router = APIRouter()
router.include_router(auth.router, prefix="/auth", tags=["Auth"])
router.include_router(blogs.router, tags=["Blogs"])
router.include_router(projects.router, tags=["Projects"])
router.include_router(categories.router, tags=["Categories"])
router.include_router(tags.router, tags=["Tags"])
router.include_router(news.router, tags=["News"])
router.include_router(ai.router, tags=["AI"])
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
