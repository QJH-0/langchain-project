"""API v1 路由"""

from fastapi import APIRouter

from wxai.api.v1 import auth, blogs, files, health, pages, projects, users

router = APIRouter()
router.include_router(health.router, prefix="/health", tags=["Health"])
router.include_router(auth.router, prefix="/auth", tags=["Auth"])
router.include_router(users.router, prefix="/users", tags=["Users"])
router.include_router(files.router, prefix="/files", tags=["Files"])
router.include_router(blogs.router, prefix="/blogs", tags=["Blogs"])
router.include_router(projects.router, prefix="/projects", tags=["Projects"])
router.include_router(pages.router, prefix="/pages", tags=["Pages"])
