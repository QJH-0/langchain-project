"""FastAPI 应用入口"""

import logging
from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

# OpenTelemetry 导入（可选，缺少依赖时降级）
try:
    from opentelemetry import trace
    from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
    from opentelemetry.sdk.trace import TracerProvider
    from opentelemetry.sdk.trace.export import BatchSpanProcessor
    from opentelemetry.sdk.resources import Resource, SERVICE_NAME
    OTEL_AVAILABLE = True
except ImportError:
    OTEL_AVAILABLE = False
    trace = None
    FastAPIInstrumentor = None

# Jaeger 导入（可选，缺少依赖时降级）
try:
    from opentelemetry.exporter.jaeger.thrift import JaegerExporter
    JAEGER_EXPORTER_AVAILABLE = True
except ImportError:
    JAEGER_EXPORTER_AVAILABLE = False
    JaegerExporter = None

from wxai.api.v1 import router as api_v1_router
from wxai.services.workflow_engine import workflow_engine
from wxai.core.config import settings, close_redis_pool

logger = logging.getLogger(__name__)


def setup_telemetry():
    """配置 OpenTelemetry 追踪"""
    if not OTEL_AVAILABLE:
        logger.info("OpenTelemetry packages not installed, skipping telemetry setup")
        return

    if settings.JAEGER_AGENT_HOST:
        if not JAEGER_EXPORTER_AVAILABLE:
            logger.warning("Jaeger exporter not installed, skipping Jaeger setup. Install opentelemetry-exporter-jaeger to enable.")
            return

        resource = Resource.create({
            SERVICE_NAME: "wxai-api",
            "service.version": "0.8.0",
            "deployment.environment": settings.ENVIRONMENT
        })
        
        tracer_provider = TracerProvider(resource=resource)
        jaeger_exporter = JaegerExporter(
            agent_host_name=settings.JAEGER_AGENT_HOST,
            agent_port=settings.JAEGER_AGENT_PORT,
        )
        
        span_processor = BatchSpanProcessor(jaeger_exporter)
        tracer_provider.add_span_processor(span_processor)
        
        trace.set_tracer_provider(tracer_provider)
        logger.info(f"OpenTelemetry configured with Jaeger at {settings.JAEGER_AGENT_HOST}:{settings.JAEGER_AGENT_PORT}")
    else:
        logger.info("Jaeger agent host not configured, skipping OpenTelemetry setup")


def setup_sentry():
    """配置 Sentry 错误追踪"""
    if settings.SENTRY_DSN:
        import sentry_sdk
        from sentry_sdk.integrations.fastapi import FastApiIntegration
        from sentry_sdk.integrations.sqlalchemy import SqlalchemyIntegration
        
        sentry_sdk.init(
            dsn=settings.SENTRY_DSN,
            integrations=[
                FastApiIntegration(),
                SqlalchemyIntegration(),
            ],
            environment=settings.SENTRY_ENVIRONMENT,
            sample_rate=settings.SENTRY_SAMPLE_RATE,
            traces_sample_rate=settings.SENTRY_SAMPLE_RATE,
            profiles_sample_rate=1.0,
        )
        logger.info(f"Sentry configured with DSN: {settings.SENTRY_DSN[:20]}...")
    else:
        logger.info("Sentry DSN not configured, skipping Sentry setup")


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """
    应用生命周期管理
    
    在启动时初始化工作流引擎，在关闭时清理资源。
    工作流引擎初始化失败时降级运行，不阻断应用启动。
    """
    try:
        # 初始化工作流引擎（失败时降级，不阻断启动）
        logger.info("Initializing workflow engine...")
        try:
            await workflow_engine.initialize()
            if workflow_engine._initialized:
                logger.info("Workflow engine initialized successfully")
            else:
                logger.warning("Workflow engine running in degraded mode")
        except Exception as e:
            logger.warning(f"Workflow engine initialization failed, running in degraded mode: {e}")
        
        yield
        
    finally:
        # 清理资源
        logger.info("Shutting down application...")
        
        # 关闭 Redis 连接池
        await close_redis_pool()
        logger.info("Redis connection pool closed")


def create_app() -> FastAPI:
    """创建 FastAPI 应用"""
    
    # 配置 OpenTelemetry
    setup_telemetry()
    
    # 配置 Sentry
    setup_sentry()
    
    app = FastAPI(
        title="WXAI 智能内容平台",
        description="基于 LangGraph 的多代理新闻聚合系统",
        version="0.8.0",
        lifespan=lifespan,
    )

    # CORS 中间件
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[
            "http://localhost:3000",   # frontend
            "http://localhost:3001",   # admin
            "http://localhost:5173",   # vite dev server (备用)
        ],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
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
    
    # 指标端点
    @app.get("/metrics")
    async def metrics():
        """Prometheus 指标"""
        from prometheus_client import generate_latest, REGISTRY
        from prometheus_client.exposition import CONTENT_TYPE_LATEST
        from fastapi import Response
        
        return Response(
            content=generate_latest(REGISTRY),
            media_type=CONTENT_TYPE_LATEST
        )
    
    # 启用 FastAPI 自动追踪（仅在 OpenTelemetry 可用时）
    if OTEL_AVAILABLE and FastAPIInstrumentor:
        FastAPIInstrumentor.instrument_app(app)
    
    return app


# 创建应用实例
app = create_app()
