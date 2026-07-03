"""API v1 路由"""

from fastapi import APIRouter

from wxai.api.v1 import health

router = APIRouter()
router.include_router(health.router, prefix="/health", tags=["Health"])
