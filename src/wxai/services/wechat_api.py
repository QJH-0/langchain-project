"""微信 API 封装服务"""

import hashlib
import time
from datetime import datetime, timezone
from typing import Any

import httpx
from structlog import get_logger

from wxai.core.config import settings

logger = get_logger(__name__)


class WeChatAPIError(Exception):
    """微信 API 错误"""

    def __init__(self, message: str, errcode: int | None = None, errmsg: str | None = None):
        self.message = message
        self.errcode = errcode
        self.errmsg = errmsg
        super().__init__(message)


class WeChatAPIClient:
    """微信 API 客户端"""

    BASE_URL = "https://api.weixin.qq.com/cgi-bin"

    def __init__(self, app_id: str, app_secret: str):
        self.app_id = app_id
        self.app_secret = app_secret
        self._access_token: str | None = None
        self._token_expires_at: float = 0
        self._http_client = httpx.AsyncClient(timeout=30.0)

    async def close(self) -> None:
        """关闭 HTTP 客户端"""
        await self._http_client.aclose()

    async def get_access_token(self) -> str:
        """获取 Access Token，自动刷新"""
        # 检查内存缓存
        if self._access_token and time.time() < self._token_expires_at:
            return self._access_token

        # 从 Redis 获取缓存
        cache_key = f"wechat:token:{self.app_id}"
        try:
            from wxai.db.redis import get_redis_client

            redis = get_redis_client()
            cached_token = await redis.get(cache_key)
            if cached_token:
                token_data = cached_token.decode("utf-8")
                self._access_token = token_data
                self._token_expires_at = time.time() + 7000  # 提前 100 秒过期
                logger.info("Access token loaded from cache", app_id=self.app_id)
                return self._access_token
        except Exception as e:
            logger.warning("Failed to get token from Redis", error=str(e))

        # 从微信 API 获取新 Token
        url = f"{self.BASE_URL}/token"
        params = {
            "grant_type": "client_credential",
            "appid": self.app_id,
            "secret": self.app_secret,
        }

        try:
            response = await self._http_client.get(url, params=params)
            data = response.json()

            if "access_token" not in data:
                raise WeChatAPIError(
                    f"Failed to get access token: {data.get('errmsg', 'Unknown error')}",
                    errcode=data.get("errcode"),
                    errmsg=data.get("errmsg"),
                )

            self._access_token = data["access_token"]
            expires_in = data.get("expires_in", 7200)
            self._token_expires_at = time.time() + expires_in - 60  # 提前 60 秒过期

            # 缓存到 Redis
            try:
                redis = get_redis_client()
                await redis.setex(cache_key, expires_in - 60, self._access_token)
                logger.info("Access token cached", app_id=self.app_id, expires_in=expires_in)
            except Exception as e:
                logger.warning("Failed to cache token to Redis", error=str(e))

            return self._access_token

        except httpx.HTTPError as e:
            logger.error("HTTP error getting access token", error=str(e))
            raise WeChatAPIError(f"HTTP error: {str(e)}")

    async def _request(self, method: str, endpoint: str, **kwargs: Any) -> dict[str, Any]:
        """通用请求方法"""
        access_token = await self.get_access_token()
        url = f"{self.BASE_URL}/{endpoint}?access_token={access_token}"

        try:
            response = await self._http_client.request(method, url, **kwargs)
            data = response.json()

            # 检查微信 API 错误
            if "errcode" in data and data["errcode"] != 0:
                errcode = data["errcode"]
                errmsg = data.get("errmsg", "Unknown error")

                # Token 失效，清除缓存并重试
                if errcode in [40001, 40014, 42001]:
                    logger.warning("Access token expired, clearing cache", errcode=errcode)
                    self._access_token = None
                    self._token_expires_at = 0
                    try:
                        redis = get_redis_client()
                        await redis.delete(f"wechat:token:{self.app_id}")
                    except Exception:
                        pass
                    # 重试一次
                    access_token = await self.get_access_token()
                    url = f"{self.BASE_URL}/{endpoint}?access_token={access_token}"
                    response = await self._http_client.request(method, url, **kwargs)
                    data = response.json()
                    if "errcode" in data and data["errcode"] != 0:
                        raise WeChatAPIError(
                            f"WeChat API error after retry: {errmsg}",
                            errcode=data["errcode"],
                            errmsg=data.get("errmsg"),
                        )

                raise WeChatAPIError(
                    f"WeChat API error: {errmsg}",
                    errcode=errcode,
                    errmsg=errmsg,
                )

            return data

        except httpx.HTTPError as e:
            logger.error("HTTP error in request", error=str(e))
            raise WeChatAPIError(f"HTTP error: {str(e)}")

    async def upload_image(self, image_data: bytes, filename: str, is_permanent: bool = False, use_cache: bool = True) -> str:
        """
        上传图片（带去重）

        Args:
            image_data: 图片二进制数据
            filename: 文件名
            is_permanent: 是否为永久素材（封面图需要永久素材）
            use_cache: 是否使用去重缓存（永久素材不使用缓存）

        Returns:
            微信图片 URL 或 media_id
        """
        # 永久素材不使用去重缓存
        if not is_permanent and use_cache:
            # 计算 MD5 去重
            md5_hash = hashlib.md5(image_data).hexdigest()
            cache_key = f"wechat:image:{self.app_id}:{md5_hash}"
            
            try:
                from wxai.db.redis import get_redis_client
                redis = get_redis_client()
                cached_url = await redis.get(cache_key)
                if cached_url:
                    logger.info("Image upload skipped (cache hit)", md5=md5_hash)
                    return cached_url.decode("utf-8")
            except Exception as e:
                logger.warning("Failed to check image cache", error=str(e))

        if is_permanent:
            endpoint = "material/add_material"
            params = {"type": "image"}
        else:
            endpoint = "media/uploadimg"
            params = {}

        files = {"media": (filename, image_data)}

        data = await self._request("POST", endpoint, params=params, files=files)

        result = data["media_id"] if is_permanent else data["url"]
        
        # 缓存正文图片 URL
        if not is_permanent and use_cache:
            try:
                from wxai.db.redis import get_redis_client
                redis = get_redis_client()
                await redis.setex(cache_key, 86400 * 7, result)  # 缓存 7 天
                logger.info("Image URL cached", md5=md5_hash, url=result)
            except Exception as e:
                logger.warning("Failed to cache image URL", error=str(e))

        return result

    async def create_draft(self, articles: list[dict[str, Any]]) -> str:
        """
        创建草稿

        Args:
            articles: 文章列表，每篇文章包含 title, author, content, thumb_media_id 等字段

        Returns:
            草稿 media_id
        """
        payload = {"articles": articles}
        data = await self._request("POST", "draft/add", json=payload)
        return data["media_id"]

    async def update_draft(self, media_id: str, articles: list[dict[str, Any]]) -> bool:
        """
        更新草稿

        Args:
            media_id: 草稿 media_id
            articles: 文章列表

        Returns:
            是否成功
        """
        payload = {"media_id": media_id, "articles": articles}
        await self._request("POST", "draft/update", json=payload)
        return True

    async def delete_draft(self, media_id: str) -> bool:
        """
        删除草稿

        Args:
            media_id: 草稿 media_id

        Returns:
            是否成功
        """
        payload = {"media_id": media_id}
        await self._request("POST", "draft/delete", json=payload)
        return True

    async def get_draft_list(self, offset: int = 0, count: int = 20) -> dict[str, Any]:
        """
        获取草稿列表

        Args:
            offset: 偏移量
            count: 数量

        Returns:
            草稿列表数据
        """
        payload = {"offset": offset, "count": count, "no_content": 0}
        return await self._request("POST", "draft/list", json=payload)

    async def publish_article(self, media_id: str) -> str:
        """
        发布文章

        Args:
            media_id: 草稿 media_id

        Returns:
            发布后的 article_id
        """
        payload = {"media_id": media_id}
        data = await self._request("POST", "freepublish/submit", json=payload)
        return data["publish_id"]

    async def get_publish_status(self, publish_id: str) -> dict[str, Any]:
        """
        获取发布状态

        Args:
            publish_id: 发布 ID

        Returns:
            发布状态数据
        """
        payload = {"publish_id": publish_id}
        return await self._request("POST", "freepublish/get", json=payload)

    async def delete_published_article(self, article_id: str) -> bool:
        """
        删除已发布文章

        Args:
            article_id: 文章 ID

        Returns:
            是否成功
        """
        payload = {"article_id": article_id, "open_id": 0}
        await self._request("POST", "freepublish/delete", json=payload)
        return True
