"""API v1 路由"""

from fastapi import APIRouter

from wxai.api.v1 import auth, files, health, users

router = APIRouter()
router.include_router(health.router, prefix="/health", tags=["Health"])
router.include_router(auth.router, prefix="/auth", tags=["Auth"])
router.include_router(users.router, prefix="/users", tags=["Users"])
router.include_router(files.router, prefix="/files", tags=["Files"])
