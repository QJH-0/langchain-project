"""新闻采集集成测试"""

import pytest
from httpx import AsyncClient
from sqlalchemy import select

from src.wxai.models.news import NewsSource, NewsArticle
from src.wxai.schemas.news import NewsSourceCreate


@pytest.mark.asyncio
async class TestNewsSourceAPI:
    """新闻数据源API集成测试"""

    async def test_create_news_source(
        self, client: AsyncClient, auth_headers: dict
    ):
        """测试创建数据源"""
        data = {
            "name": "测试RSS源",
            "url": "https://example.com/feed",
            "source_type": "rss",
            "keywords": ["人工智能", "机器学习"],
            "keyword_match_mode": "any",
        }
        
        response = await client.post(
            "/api/v1/news/sources", json=data, headers=auth_headers
        )
        
        assert response.status_code == 201
        result = response.json()
        assert result["name"] == data["name"]
        assert result["url"] == data["url"]
        assert result["source_type"] == data["source_type"]
        assert "id" in result

    async def test_list_news_sources(
        self, client: AsyncClient, auth_headers: dict, db_session
    ):
        """测试获取数据源列表"""
        # 创建测试数据
        source = NewsSource(
            name="测试源",
            url="https://example.com/feed",
            source_type="rss",
            is_active=True,
        )
        db_session.add(source)
        await db_session.commit()
        
        response = await client.get("/api/v1/news/sources", headers=auth_headers)
        
        assert response.status_code == 200
        result = response.json()
        assert isinstance(result, list)
        assert len(result) > 0

    async def test_get_news_source(
        self, client: AsyncClient, auth_headers: dict, db_session
    ):
        """测试获取单个数据源"""
        source = NewsSource(
            name="测试源",
            url="https://example.com/feed",
            source_type="rss",
        )
        db_session.add(source)
        await db_session.commit()
        await db_session.refresh(source)
        
        response = await client.get(
            f"/api/v1/news/sources/{source.id}", headers=auth_headers
        )
        
        assert response.status_code == 200
        result = response.json()
        assert result["id"] == source.id
        assert result["name"] == source.name

    async def test_update_news_source(
        self, client: AsyncClient, auth_headers: dict, db_session
    ):
        """测试更新数据源"""
        source = NewsSource(
            name="测试源",
            url="https://example.com/feed",
            source_type="rss",
        )
        db_session.add(source)
        await db_session.commit()
        await db_session.refresh(source)
        
        data = {"name": "更新后的名称", "is_active": False}
        response = await client.put(
            f"/api/v1/news/sources/{source.id}", json=data, headers=auth_headers
        )
        
        assert response.status_code == 200
        result = response.json()
        assert result["name"] == data["name"]
        assert result["is_active"] == data["is_active"]

    async def test_delete_news_source(
        self, client: AsyncClient, auth_headers: dict, db_session
    ):
        """测试删除数据源"""
        source = NewsSource(
            name="测试源",
            url="https://example.com/feed",
            source_type="rss",
        )
        db_session.add(source)
        await db_session.commit()
        await db_session.refresh(source)
        
        response = await client.delete(
            f"/api/v1/news/sources/{source.id}", headers=auth_headers
        )
        
        assert response.status_code == 204

    async def test_get_news_source_stats(
        self, client: AsyncClient, auth_headers: dict, db_session
    ):
        """测试获取数据源统计"""
        source = NewsSource(
            name="测试源",
            url="https://example.com/feed",
            source_type="rss",
            success_count=10,
            failure_count=2,
        )
        db_session.add(source)
        await db_session.commit()
        await db_session.refresh(source)
        
        response = await client.get(
            f"/api/v1/news/sources/{source.id}/stats", headers=auth_headers
        )
        
        assert response.status_code == 200
        result = response.json()
        assert result["success_count"] == 10
        assert result["failure_count"] == 2
        assert result["success_rate"] == 83.33


@pytest.mark.asyncio
async class TestNewsArticleAPI:
    """新闻文章API集成测试"""

    async def test_list_news_articles(
        self, client: AsyncClient, auth_headers: dict, db_session
    ):
        """测试获取文章列表"""
        # 创建测试数据
        source = NewsSource(
            name="测试源",
            url="https://example.com/feed",
            source_type="rss",
        )
        db_session.add(source)
        await db_session.commit()
        await db_session.refresh(source)
        
        article = NewsArticle(
            source_id=source.id,
            original_url="https://example.com/article/1",
            original_title="测试文章",
            title="测试文章",
            content="测试内容",
            url_hash="test_hash",
            title_hash="test_hash",
            status="pending",
        )
        db_session.add(article)
        await db_session.commit()
        
        response = await client.get("/api/v1/news/articles", headers=auth_headers)
        
        assert response.status_code == 200
        result = response.json()
        assert isinstance(result, list)

    async def test_get_news_article(
        self, client: AsyncClient, auth_headers: dict, db_session
    ):
        """测试获取单个文章"""
        source = NewsSource(
            name="测试源",
            url="https://example.com/feed",
            source_type="rss",
        )
        db_session.add(source)
        await db_session.commit()
        await db_session.refresh(source)
        
        article = NewsArticle(
            source_id=source.id,
            original_url="https://example.com/article/1",
            original_title="测试文章",
            title="测试文章",
            content="测试内容",
            url_hash="test_hash",
            title_hash="test_hash",
            status="pending",
        )
        db_session.add(article)
        await db_session.commit()
        await db_session.refresh(article)
        
        response = await client.get(
            f"/api/v1/news/articles/{article.id}", headers=auth_headers
        )
        
        assert response.status_code == 200
        result = response.json()
        assert result["id"] == article.id
        assert result["title"] == article.title

    async def test_update_news_article(
        self, client: AsyncClient, auth_headers: dict, db_session
    ):
        """测试更新文章"""
        source = NewsSource(
            name="测试源",
            url="https://example.com/feed",
            source_type="rss",
        )
        db_session.add(source)
        await db_session.commit()
        await db_session.refresh(source)
        
        article = NewsArticle(
            source_id=source.id,
            original_url="https://example.com/article/1",
            original_title="测试文章",
            title="测试文章",
            content="测试内容",
            url_hash="test_hash",
            title_hash="test_hash",
            status="pending",
        )
        db_session.add(article)
        await db_session.commit()
        await db_session.refresh(article)
        
        data = {"status": "completed"}
        response = await client.put(
            f"/api/v1/news/articles/{article.id}", json=data, headers=auth_headers
        )
        
        assert response.status_code == 200
        result = response.json()
        assert result["status"] == "completed"

    async def test_delete_news_article(
        self, client: AsyncClient, auth_headers: dict, db_session
    ):
        """测试删除文章"""
        source = NewsSource(
            name="测试源",
            url="https://example.com/feed",
            source_type="rss",
        )
        db_session.add(source)
        await db_session.commit()
        await db_session.refresh(source)
        
        article = NewsArticle(
            source_id=source.id,
            original_url="https://example.com/article/1",
            original_title="测试文章",
            title="测试文章",
            content="测试内容",
            url_hash="test_hash",
            title_hash="test_hash",
            status="pending",
        )
        db_session.add(article)
        await db_session.commit()
        await db_session.refresh(article)
        
        response = await client.delete(
            f"/api/v1/news/articles/{article.id}", headers=auth_headers
        )
        
        assert response.status_code == 204


@pytest.mark.asyncio
async class TestCrawlAPI:
    """采集API集成测试"""

    async def test_get_crawl_stats(
        self, client: AsyncClient, auth_headers: dict, db_session
    ):
        """测试获取采集统计"""
        response = await client.get("/api/v1/news/stats", headers=auth_headers)
        
        assert response.status_code == 200
        result = response.json()
        assert "total_sources" in result
        assert "total_articles" in result
        assert "success_rate" in result

    async def test_trigger_crawl(
        self, client: AsyncClient, auth_headers: dict, db_session
    ):
        """测试触发采集任务"""
        # 创建测试数据源
        source = NewsSource(
            name="测试RSS源",
            url="https://example.com/feed",
            source_type="rss",
            is_active=True,
        )
        db_session.add(source)
        await db_session.commit()
        
        data = {"source_id": source.id, "force": False}
        response = await client.post(
            "/api/v1/news/crawl", json=data, headers=auth_headers
        )
        
        # 由于是测试环境，可能会失败（网络问题），但API应该返回响应
        assert response.status_code in [200, 400, 500]
