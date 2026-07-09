"""Celery 应用配置

提供 Celery 应用实例，用于异步任务处理。
当前为最小实现，后续可扩展任务模块。
"""

import logging

from celery import Celery

from wxai.core.config import settings

logger = logging.getLogger(__name__)

# 创建 Celery 应用
celery_app = Celery(
    "wxai",
    broker=settings.REDIS_URL,
    backend=settings.REDIS_URL,
)

# 配置
celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="Asia/Shanghai",
    enable_utc=True,
    task_track_started=True,
    task_time_limit=30 * 60,  # 30 分钟超时
    task_soft_time_limit=25 * 60,  # 25 分钟软超时
    worker_prefetch_multiplier=1,
    worker_max_tasks_per_child=1000,
)

# 自动发现任务（后续添加 tasks 模块后启用）
# celery_app.autodiscover_tasks(["wxai.tasks"])

logger.info("Celery app configured")
