"""FastAPI 应用主入口"""

from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from wxai.core.config import settings
from wxai.db.session import close_db, init_db
from wxai.middleware.cors import setup_cors
from wxai.middleware.exception import setup_exception_handlers
from wxai.middleware.logging import LoggingMiddleware, configure_logging
from wxai.middleware.request_id import RequestIDMiddleware
from wxai.api.v1 import auth, health, users


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """应用生命周期管理"""
    # 启动时执行
    configure_logging()
    await init_db()
    yield
    # 关闭时执行
    await close_db()


def create_app() -> FastAPI:
    """创建 FastAPI 应用"""
    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description="WXAI 智能内容平台 API",
        debug=settings.app_debug,
        lifespan=lifespan,
    )

    # 配置中间件
    setup_cors(app)
    app.add_middleware(RequestIDMiddleware)
    app.add_middleware(LoggingMiddleware)
    setup_exception_handlers(app)

    # 注册路由
    app.include_router(health.router, prefix="/api/v1", tags=["Health"])
    app.include_router(auth.router, prefix="/api/v1/auth", tags=["Auth"])
    app.include_router(users.router, prefix="/api/v1/users", tags=["Users"])

    # 根路径
    @app.get("/")
    async def root() -> dict[str, str]:
        return {
            "name": settings.app_name,
            "version": settings.app_version,
            "status": "running",
        }

    return app


app = create_app()
