"""API v1 路由"""

from fastapi import APIRouter

from wxai.api.v1 import auth, blogs, categories, comments, files, health, news, pages, projects, tags, users, ai, wechat, workflows, search, mcp

router = APIRouter()
router.include_router(health.router, prefix="/health", tags=["Health"])
router.include_router(auth.router, prefix="/auth", tags=["Auth"])
router.include_router(users.router, prefix="/users", tags=["Users"])
router.include_router(files.router, prefix="/files", tags=["Files"])
router.include_router(blogs.router, prefix="/blogs", tags=["Blogs"])
router.include_router(categories.router, prefix="/categories", tags=["Categories"])
router.include_router(tags.router, prefix="/tags", tags=["Tags"])
router.include_router(projects.router, prefix="/projects", tags=["Projects"])
router.include_router(pages.router, prefix="/pages", tags=["Pages"])
router.include_router(comments.router, prefix="/comments", tags=["Comments"])
router.include_router(news.router, tags=["News"])
router.include_router(ai.router, tags=["AI"])
router.include_router(wechat.router, tags=["WeChat"])
router.include_router(workflows.router, tags=["Workflows"])
router.include_router(search.router, tags=["Search"])
router.include_router(mcp.router, tags=["MCP"])
