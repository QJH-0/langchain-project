"""FastAPI 应用入口"""

import logging
from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI

from wxai.api.v1 import router as api_v1_router
from wxai.services.workflow_engine import workflow_engine

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """
    应用生命周期管理
    
    在启动时初始化工作流引擎，在关闭时清理资源
    """
    try:
        # 初始化工作流引擎
        logger.info("Initializing workflow engine...")
        await workflow_engine.initialize()
        logger.info("Workflow engine initialized successfully")
        
        yield
        
    except Exception as e:
        logger.error(f"Error during application startup: {e}")
        raise
    
    finally:
        # 清理资源
        logger.info("Shutting down application...")


def create_app() -> FastAPI:
    """创建 FastAPI 应用"""
    
    app = FastAPI(
        title="WXAI 智能内容平台",
        description="基于 LangGraph 的多代理新闻聚合系统",
        version="0.8.0",
        lifespan=lifespan,
    )
    
    # 注册 API 路由
    app.include_router(api_v1_router, prefix="/api/v1")
    
    # 健康检查端点
    @app.get("/health")
    async def health_check():
        """健康检查"""
        return {
            "status": "ok",
            "workflow_engine": "initialized" if workflow_engine._initialized else "not_initialized"
        }
    
    return app


# 创建应用实例
app = create_app()
