"""微信草稿箱管理服务"""

from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from structlog import get_logger

from wxai.models.wechat import DraftStatus, WeChatAccount, WeChatDraft
from wxai.services.wechat_api import WeChatAPIClient, WeChatAPIError
from wxai.services.wechat_html import WeChatHTMLConverter
from wxai.services.wechat_image import WeChatImageProcessor, ImageProcessingError

logger = get_logger(__name__)


class WeChatDraftService:
    """微信草稿箱服务"""

    def __init__(self, db: AsyncSession):
        self.db = db
        self.image_processor = WeChatImageProcessor()

    async def create_draft(
        self,
        account_id: str,
        title: str,
        content: str,
        author: str | None = None,
        digest: str | None = None,
        cover_image_url: str | None = None,
        cover_image_data: bytes | None = None,
        theme: str = "default",
        content_type: str = "markdown",
    ) -> WeChatDraft:
        """
        创建草稿

        Args:
            account_id: 微信账号 ID
            title: 标题
            content: 内容（Markdown 或 HTML）
            author: 作者
            digest: 摘要
            cover_image_url: 封面图 URL
            cover_image_data: 封面图二进制数据
            theme: 主题
            content_type: 内容类型（markdown 或 html）

        Returns:
            草稿记录
        """
        # 获取账号信息
        account = await self._get_account(account_id)
        if not account:
            raise ValueError(f"WeChat account not found: {account_id}")

        # 转换内容为 HTML
        if content_type == "markdown":
            converter = WeChatHTMLConverter(theme=theme)
            html_content = converter.markdown_to_html(content)
        else:
            html_content = content

        # 处理封面图
        thumb_media_id = None
        if cover_image_data:
            try:
                # 压缩图片
                processed_data, ext = self.image_processor.process_image(
                    cover_image_data,
                    max_size=WeChatImageProcessor.MAX_COVER_SIZE,
                )
                # 上传到微信获取 media_id
                client = WeChatAPIClient(account.app_id, account.app_secret)
                thumb_media_id = await client.upload_image(
                    processed_data, f"cover.{ext}", is_permanent=True
                )
                await client.close()
            except (ImageProcessingError, WeChatAPIError) as e:
                logger.warning("Failed to process cover image", error=str(e))

        # 创建草稿记录
        draft = WeChatDraft(
            id=str(uuid4()),
            account_id=account_id,
            title=title,
            author=author or account.author,
            digest=digest,
            content=html_content,
            cover_image_url=cover_image_url,
            thumb_media_id=thumb_media_id,
            show_cover_pic=bool(thumb_media_id),
            status=DraftStatus.DRAFT,
            metadata={"theme": theme, "content_type": content_type},
        )

        self.db.add(draft)
        await self.db.commit()
        await self.db.refresh(draft)

        logger.info("Draft created", draft_id=draft.id, title=title)
        return draft

    async def publish_to_wechat(self, draft_id: str) -> str:
        """
        发布草稿到微信公众号

        Args:
            draft_id: 草稿 ID

        Returns:
            微信 media_id
        """
        draft = await self._get_draft(draft_id)
        if not draft:
            raise ValueError(f"Draft not found: {draft_id}")

        account = await self._get_account(draft.account_id)
        if not account:
            raise ValueError(f"WeChat account not found: {draft.account_id}")

        # 构建文章数据
        article = {
            "title": draft.title,
            "author": draft.author or "",
            "digest": draft.digest or "",
            "content": draft.content,
            "thumb_media_id": draft.thumb_media_id or "",
            "show_cover_pic": 1 if draft.show_cover_pic else 0,
            "need_open_comment": 0,
            "only_fans_can_comment": 0,
        }

        # 上传到微信
        client = WeChatAPIClient(account.app_id, account.app_secret)
        try:
            media_id = await client.create_draft([article])
            
            # 更新草稿记录
            draft.wechat_media_id = media_id
            draft.status = DraftStatus.PENDING_REVIEW
            draft.last_sync_at = datetime.now(timezone.utc)
            
            await self.db.commit()
            await self.db.refresh(draft)
            
            logger.info("Draft published to WeChat", draft_id=draft_id, media_id=media_id)
            return media_id
            
        except WeChatAPIError as e:
            draft.status = DraftStatus.FAILED
            draft.error_message = str(e)
            draft.retry_count += 1
            await self.db.commit()
            raise
        finally:
            await client.close()

    async def sync_drafts(self, account_id: str) -> int:
        """
        同步微信草稿列表

        Args:
            account_id: 微信账号 ID

        Returns:
            同步的草稿数量
        """
        account = await self._get_account(account_id)
        if not account:
            raise ValueError(f"WeChat account not found: {account_id}")

        client = WeChatAPIClient(account.app_id, account.app_secret)
        try:
            offset = 0
            count = 20
            total_synced = 0

            while True:
                result = await client.get_draft_list(offset=offset, count=count)
                items = result.get("item", [])

                if not items:
                    break

                for item in items:
                    news_item = item.get("content", {}).get("news_item", [])
                    if news_item:
                        article = news_item[0]
                        media_id = item.get("media_id")
                        
                        # 检查是否已存在
                        existing = await self.db.execute(
                            select(WeChatDraft).where(
                                WeChatDraft.wechat_media_id == media_id
                            )
                        )
                        existing_draft = existing.scalar_one_or_none()

                        if not existing_draft:
                            # 创建新草稿记录
                            draft = WeChatDraft(
                                id=str(uuid4()),
                                account_id=account_id,
                                wechat_media_id=media_id,
                                title=article.get("title", ""),
                                author=article.get("author", ""),
                                digest=article.get("digest", ""),
                                content=article.get("content", ""),
                                thumb_media_id=article.get("thumb_media_id"),
                                show_cover_pic=article.get("show_cover_pic", 0) == 1,
                                status=DraftStatus.DRAFT,
                                last_sync_at=datetime.now(timezone.utc),
                            )
                            self.db.add(draft)
                            total_synced += 1

                offset += count
                if len(items) < count:
                    break

            await self.db.commit()
            
            # 更新账号同步时间
            account.last_sync_at = datetime.now(timezone.utc)
            await self.db.commit()

            logger.info("Drafts synced", account_id=account_id, count=total_synced)
            return total_synced

        finally:
            await client.close()

    async def update_draft(
        self,
        draft_id: str,
        title: str | None = None,
        content: str | None = None,
        author: str | None = None,
        digest: str | None = None,
    ) -> WeChatDraft:
        """
        更新草稿

        Args:
            draft_id: 草稿 ID
            title: 标题
            content: 内容
            author: 作者
            digest: 摘要

        Returns:
            更新后的草稿
        """
        draft = await self._get_draft(draft_id)
        if not draft:
            raise ValueError(f"Draft not found: {draft_id}")

        if title:
            draft.title = title
        if content:
            draft.content = content
        if author:
            draft.author = author
        if digest:
            draft.digest = digest

        await self.db.commit()
        await self.db.refresh(draft)

        logger.info("Draft updated", draft_id=draft_id)
        return draft

    async def delete_draft(self, draft_id: str) -> bool:
        """
        删除草稿

        Args:
            draft_id: 草稿 ID

        Returns:
            是否成功
        """
        draft = await self._get_draft(draft_id)
        if not draft:
            raise ValueError(f"Draft not found: {draft_id}")

        # 如果已同步到微信，删除微信端的草稿
        if draft.wechat_media_id:
            account = await self._get_account(draft.account_id)
            if account:
                client = WeChatAPIClient(account.app_id, account.app_secret)
                try:
                    await client.delete_draft(draft.wechat_media_id)
                except WeChatAPIError as e:
                    logger.warning("Failed to delete WeChat draft", error=str(e))
                finally:
                    await client.close()

        # 删除数据库记录
        await self.db.delete(draft)
        await self.db.commit()

        logger.info("Draft deleted", draft_id=draft_id)
        return True

    async def get_draft(self, draft_id: str) -> WeChatDraft | None:
        """获取草稿"""
        return await self._get_draft(draft_id)

    async def list_drafts(
        self,
        account_id: str | None = None,
        status: DraftStatus | None = None,
        offset: int = 0,
        limit: int = 20,
    ) -> tuple[list[WeChatDraft], int]:
        """
        列出草稿

        Args:
            account_id: 账号 ID
            status: 状态筛选
            offset: 偏移量
            limit: 数量

        Returns:
            (草稿列表, 总数)
        """
        query = select(WeChatDraft)

        if account_id:
            query = query.where(WeChatDraft.account_id == account_id)
        if status:
            query = query.where(WeChatDraft.status == status)

        # 获取总数
        count_query = select(WeChatDraft.id)
        if account_id:
            count_query = count_query.where(WeChatDraft.account_id == account_id)
        if status:
            count_query = count_query.where(WeChatDraft.status == status)

        total_result = await self.db.execute(count_query)
        total = len(total_result.all())

        # 获取分页数据
        query = query.order_by(WeChatDraft.created_at.desc()).offset(offset).limit(limit)
        result = await self.db.execute(query)
        drafts = result.scalars().all()

        return list(drafts), total

    async def _get_account(self, account_id: str) -> WeChatAccount | None:
        """获取账号"""
        result = await self.db.execute(
            select(WeChatAccount).where(WeChatAccount.id == account_id)
        )
        return result.scalar_one_or_none()

    async def _get_draft(self, draft_id: str) -> WeChatDraft | None:
        """获取草稿"""
        result = await self.db.execute(
            select(WeChatDraft).where(WeChatDraft.id == draft_id)
        )
        return result.scalar_one_or_none()
