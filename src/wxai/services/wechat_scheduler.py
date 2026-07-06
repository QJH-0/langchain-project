"""微信定时发布服务"""

from datetime import datetime, timezone
from typing import Any

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from structlog import get_logger

from wxai.db.redis import get_redis_client
from wxai.models.wechat import DraftStatus, WeChatDraft
from wxai.services.wechat_draft import WeChatDraftService

logger = get_logger(__name__)


class WeChatScheduler:
    """微信定时发布调度器"""

    def __init__(self):
        self.scheduler = AsyncIOScheduler(timezone="UTC")
        self.redis_key = "wechat:scheduled_drafts"
        self.is_running = False

    async def start(self) -> None:
        """启动调度器"""
        if not self.is_running:
            self.scheduler.start()
            self.is_running = True
            logger.info("WeChat scheduler started")

            # 恢复未完成的定时任务
            await self._restore_scheduled_tasks()

    async def stop(self) -> None:
        """停止调度器"""
        if self.is_running:
            self.scheduler.shutdown()
            self.is_running = False
            logger.info("WeChat scheduler stopped")

    async def schedule_draft(
        self,
        draft_id: str,
        scheduled_time: datetime,
        db: Any,
    ) -> bool:
        """
        定时发布草稿

        Args:
            draft_id: 草稿 ID
            scheduled_time: 计划发布时间
            db: 数据库会话

        Returns:
            是否成功
        """
        if scheduled_time.tzinfo is None:
            scheduled_time = scheduled_time.replace(tzinfo=timezone.utc)

        now = datetime.now(timezone.utc)
        if scheduled_time <= now:
            raise ValueError("Scheduled time must be in the future")

        # 添加到 Redis 有序集合
        redis = get_redis_client()
        score = scheduled_time.timestamp()
        await redis.zadd(self.redis_key, {draft_id: score})

        # 添加到 APScheduler
        job_id = f"wechat_draft_{draft_id}"
        self.scheduler.add_job(
            self._publish_scheduled_draft,
            "date",
            run_date=scheduled_time,
            args=[draft_id, db],
            id=job_id,
            replace_existing=True,
        )

        logger.info(
            "Draft scheduled",
            draft_id=draft_id,
            scheduled_time=scheduled_time.isoformat(),
        )
        return True

    async def cancel_schedule(self, draft_id: str) -> bool:
        """
        取消定时发布

        Args:
            draft_id: 草稿 ID

        Returns:
            是否成功
        """
        # 从 Redis 移除
        redis = get_redis_client()
        await redis.zrem(self.redis_key, draft_id)

        # 从 APScheduler 移除
        job_id = f"wechat_draft_{draft_id}"
        if self.scheduler.get_job(job_id):
            self.scheduler.remove_job(job_id)

        logger.info("Schedule cancelled", draft_id=draft_id)
        return True

    async def get_scheduled_drafts(self) -> list[dict[str, Any]]:
        """
        获取所有定时发布的草稿

        Returns:
            草稿列表
        """
        redis = get_redis_client()
        now = datetime.now(timezone.utc).timestamp()
        
        # 获取所有未过期的定时任务
        drafts = await redis.zrangebyscore(self.redis_key, now, "+inf", withscores=True)
        
        result = []
        for draft_id, score in drafts:
            result.append({
                "draft_id": draft_id.decode("utf-8"),
                "scheduled_time": datetime.fromtimestamp(score, tz=timezone.utc).isoformat(),
            })
        
        return result

    async def _publish_scheduled_draft(self, draft_id: str, db: Any) -> None:
        """
        发布定时草稿（内部方法）

        Args:
            draft_id: 草稿 ID
            db: 数据库会话
        """
        try:
            draft_service = WeChatDraftService(db)
            
            # 获取草稿
            draft = await draft_service.get_draft(draft_id)
            if not draft:
                logger.error("Draft not found for scheduled publish", draft_id=draft_id)
                return

            # 检查状态
            if draft.status != DraftStatus.SCHEDULED:
                logger.warning(
                    "Draft not in scheduled status",
                    draft_id=draft_id,
                    status=draft.status,
                )
                return

            # 发布到微信
            await draft_service.publish_to_wechat(draft_id)

            # 从 Redis 移除
            redis = get_redis_client()
            await redis.zrem(self.redis_key, draft_id)

            logger.info("Scheduled draft published", draft_id=draft_id)

        except Exception as e:
            logger.error("Failed to publish scheduled draft", draft_id=draft_id, error=str(e))
            
            # 更新草稿状态为失败
            try:
                draft = await draft_service.get_draft(draft_id)
                if draft:
                    draft.status = DraftStatus.FAILED
                    draft.error_message = str(e)
                    draft.retry_count += 1
                    await db.commit()
            except Exception:
                pass

    async def _restore_scheduled_tasks(self) -> None:
        """
        恢复未完成的定时任务
        """
        redis = get_redis_client()
        now = datetime.now(timezone.utc).timestamp()
        
        # 获取所有未过期的定时任务
        drafts = await redis.zrangebyscore(self.redis_key, now, "+inf", withscores=True)
        
        for draft_id, score in drafts:
            draft_id_str = draft_id.decode("utf-8")
            scheduled_time = datetime.fromtimestamp(score, tz=timezone.utc)
            
            job_id = f"wechat_draft_{draft_id_str}"
            
            # 检查是否已存在
            if not self.scheduler.get_job(job_id):
                # 重新添加到调度器
                # 注意：这里需要 db 会话，暂时跳过，实际使用时需要注入
                logger.info(
                    "Restoring scheduled task",
                    draft_id=draft_id_str,
                    scheduled_time=scheduled_time.isoformat(),
                )

    async def cleanup_expired_tasks(self) -> int:
        """
        清理过期任务

        Returns:
            清理的任务数量
        """
        redis = get_redis_client()
        now = datetime.now(timezone.utc).timestamp()
        
        # 移除所有过期的任务
        count = await redis.zremrangebyscore(self.redis_key, "-inf", now)
        
        if count > 0:
            logger.info("Expired tasks cleaned", count=count)
        
        return count


# 全局调度器实例
_scheduler: WeChatScheduler | None = None


def get_scheduler() -> WeChatScheduler:
    """获取全局调度器实例"""
    global _scheduler
    if _scheduler is None:
        _scheduler = WeChatScheduler()
    return _scheduler
