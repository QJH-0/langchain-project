"""健康检查端点"""

import time
from typing import Any

from fastapi import APIRouter, Depends, Request
from httpx import AsyncClient

from wxai.core.config import settings
from wxai.schemas.health import DependencyStatus, HealthStatus, ReadyStatus

router = APIRouter()


@router.get("/health", response_model=HealthStatus, tags=["Health"])
async def health_check() -> HealthStatus:
    """存活检查 - 服务是否运行"""
    return HealthStatus(status="ok", version=settings.app_version)


async def check_postgresql() -> DependencyStatus:
    """检查 PostgreSQL 连接"""
    start_time = time.time()
    try:
        from wxai.db.session import engine

        async with engine.connect() as conn:
            await conn.execute("SELECT 1")
        latency = (time.time() - start_time) * 1000
        return DependencyStatus(
            name="postgresql",
            status="healthy",
            latency_ms=latency,
        )
    except Exception as e:
        latency = (time.time() - start_time) * 1000
        return DependencyStatus(
            name="postgresql",
            status="unhealthy",
            latency_ms=latency,
            details={"error": str(e)},
        )


async def check_redis() -> DependencyStatus:
    """检查 Redis 连接"""
    start_time = time.time()
    try:
        import redis.asyncio as redis

        client = redis.from_url(settings.redis_url)
        await client.ping()
        await client.close()
        latency = (time.time() - start_time) * 1000
        return DependencyStatus(
            name="redis",
            status="healthy",
            latency_ms=latency,
        )
    except Exception as e:
        latency = (time.time() - start_time) * 1000
        return DependencyStatus(
            name="redis",
            status="unhealthy",
            latency_ms=latency,
            details={"error": str(e)},
        )


async def check_elasticsearch() -> DependencyStatus:
    """检查 Elasticsearch 连接"""
    start_time = time.time()
    try:
        async with AsyncClient() as client:
            response = await client.get(f"{settings.es_url}/_cluster/health", timeout=5.0)
            response.raise_for_status()
        latency = (time.time() - start_time) * 1000
        return DependencyStatus(
            name="elasticsearch",
            status="healthy",
            latency_ms=latency,
        )
    except Exception as e:
        latency = (time.time() - start_time) * 1000
        return DependencyStatus(
            name="elasticsearch",
            status="unhealthy",
            latency_ms=latency,
            details={"error": str(e)},
        )


async def check_minio() -> DependencyStatus:
    """检查 MinIO 连接"""
    start_time = time.time()
    try:
        from minio import Minio

        client = Minio(
            f"{settings.minio_host}:{settings.minio_port}",
            access_key=settings.minio_access_key,
            secret_key=settings.minio_secret_key,
            secure=settings.minio_use_ssl,
        )
        client.list_buckets()
        latency = (time.time() - start_time) * 1000
        return DependencyStatus(
            name="minio",
            status="healthy",
            latency_ms=latency,
        )
    except Exception as e:
        latency = (time.time() - start_time) * 1000
        return DependencyStatus(
            name="minio",
            status="unhealthy",
            latency_ms=latency,
            details={"error": str(e)},
        )


@router.get("/ready", response_model=ReadyStatus, tags=["Health"])
async def readiness_check() -> ReadyStatus:
    """就绪检查 - 依赖服务是否就绪"""
    dependencies = []

    # 并行检查所有依赖
    postgres_status, redis_status, es_status, minio_status = await asyncio.gather(
        check_postgresql(),
        check_redis(),
        check_elasticsearch(),
        check_minio(),
        return_exceptions=True,
    )

    dependencies.extend([postgres_status, redis_status, es_status, minio_status])

    # 检查是否有不健康的依赖
    all_healthy = all(dep.status == "healthy" for dep in dependencies)

    return ReadyStatus(
        status="ready" if all_healthy else "not_ready",
        dependencies=dependencies,
    )


@router.get("/metrics", tags=["Health"])
async def metrics_endpoint(request: Request) -> dict[str, Any]:
    """Prometheus 指标端点"""
    if not settings.metrics_enabled:
        return {"error": "Metrics disabled"}

    from prometheus_client import CONTENT_TYPE_LATEST, generate_latest

    return Response(
        content=generate_latest(),
        media_type=CONTENT_TYPE_LATEST,
    )


import asyncio
from fastapi import Response
