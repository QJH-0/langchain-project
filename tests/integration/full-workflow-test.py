"""
全链路集成测试
测试完整的业务流程：配置关键词→采集新闻→AI 处理→人工审核→微信发布
"""

import asyncio
import httpx
from typing import AsyncGenerator
import pytest


class TestFullWorkflow:
    """全链路工作流测试"""

    BASE_URL = "http://localhost:8000"
    
    @pytest.fixture
    async def client(self) -> AsyncGenerator[httpx.AsyncClient, None]:
        """创建 HTTP 客户端"""
        async with httpx.AsyncClient(base_url=self.BASE_URL, timeout=30.0) as client:
            yield client
    
    @pytest.fixture
    async def auth_token(self, client: httpx.AsyncClient) -> str:
        """获取认证 token"""
        response = await client.post(
            "/api/v1/auth/login",
            json={"username": "admin", "password": "admin123"}
        )
        assert response.status_code == 200
        return response.json()["access_token"]
    
    @pytest.fixture
    async def headers(self, auth_token: str) -> dict:
        """创建请求头"""
        return {
            "Authorization": f"Bearer {auth_token}",
            "Content-Type": "application/json"
        }
    
    @pytest.mark.asyncio
    async def test_01_health_check(self, client: httpx.AsyncClient):
        """测试 1: 健康检查"""
        response = await client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "ok"
        print("✓ 健康检查通过")
    
    @pytest.mark.asyncio
    async def test_02_configure_news_source(self, client: httpx.AsyncClient, headers: dict):
        """测试 2: 配置新闻数据源"""
        # 创建 RSS 数据源
        source_data = {
            "name": "测试 RSS 源",
            "url": "https://feeds.feedburner.com/oreilly/radar",
            "type": "rss",
            "config": {},
            "is_active": True
        }
        
        response = await client.post("/api/v1/news/sources", json=source_data, headers=headers)
        assert response.status_code == 200
        source_id = response.json()["id"]
        print(f"✓ 数据源创建成功: {source_id}")
        
        return source_id
    
    @pytest.mark.asyncio
    async def test_03_configure_keywords(self, client: httpx.AsyncClient, headers: dict):
        """测试 3: 配置采集关键词"""
        keyword_data = {
            "name": "AI 关键词",
            "keywords": "人工智能 OR 机器学习 OR 深度学习",
            "is_active": True
        }
        
        response = await client.post("/api/v1/news/keywords", json=keyword_data, headers=headers)
        assert response.status_code == 200
        keyword_id = response.json()["id"]
        print(f"✓ 关键词配置成功: {keyword_id}")
        
        return keyword_id
    
    @pytest.mark.asyncio
    async def test_04_trigger_news_crawl(self, client: httpx.AsyncClient, headers: dict, source_id: str):
        """测试 4: 触发新闻采集"""
        crawl_data = {
            "source_ids": [source_id]
        }
        
        response = await client.post("/api/v1/news/crawl", json=crawl_data, headers=headers)
        assert response.status_code == 200
        task_id = response.json()["task_id"]
        print(f"✓ 采集任务触发成功: {task_id}")
        
        # 等待采集完成
        await asyncio.sleep(10)
        
        return task_id
    
    @pytest.mark.asyncio
    async def test_05_check_crawled_articles(self, client: httpx.AsyncClient, headers: dict):
        """测试 5: 检查采集的文章"""
        response = await client.get("/api/v1/news/articles?page=1&page_size=10", headers=headers)
        assert response.status_code == 200
        articles = response.json()["items"]
        print(f"✓ 采集到 {len(articles)} 篇文章")
        
        if articles:
            article_id = articles[0]["id"]
            return article_id
        
        return None
    
    @pytest.mark.asyncio
    async def test_06_trigger_ai_processing(self, client: httpx.AsyncClient, headers: dict, article_id: str):
        """测试 6: 触发 AI 处理"""
        if not article_id:
            print("⊘ 跳过 AI 处理测试（无文章）")
            return
        
        process_data = {
            "article_id": article_id,
            "actions": ["summarize", "translate", "review"]
        }
        
        response = await client.post("/api/v1/ai/process", json=process_data, headers=headers)
        assert response.status_code == 200
        task_id = response.json()["task_id"]
        print(f"✓ AI 处理任务触发成功: {task_id}")
        
        # 等待 AI 处理完成
        await asyncio.sleep(15)
        
        return task_id
    
    @pytest.mark.asyncio
    async def test_07_check_ai_results(self, client: httpx.AsyncClient, headers: dict, article_id: str):
        """测试 7: 检查 AI 处理结果"""
        if not article_id:
            print("⊘ 跳过 AI 结果检查（无文章）")
            return
        
        response = await client.get(f"/api/v1/news/articles/{article_id}", headers=headers)
        assert response.status_code == 200
        article = response.json()
        
        print(f"✓ 文章状态: {article.get('status')}")
        print(f"✓ 文章摘要: {article.get('summary', 'N/A')[:50]}...")
    
    @pytest.mark.asyncio
    async def test_08_manual_review(self, client: httpx.AsyncClient, headers: dict, article_id: str):
        """测试 8: 人工审核"""
        if not article_id:
            print("⊘ 跳过人工审核测试（无文章）")
            return
        
        review_data = {
            "status": "approved",
            "comment": "测试通过"
        }
        
        response = await client.put(
            f"/api/v1/news/articles/{article_id}/review",
            json=review_data,
            headers=headers
        )
        assert response.status_code == 200
        print("✓ 人工审核通过")
    
    @pytest.mark.asyncio
    async def test_09_create_wechat_draft(self, client: httpx.AsyncClient, headers: dict, article_id: str):
        """测试 9: 创建微信草稿"""
        if not article_id:
            print("⊘ 跳过微信草稿测试（无文章）")
            return
        
        # 获取文章详情
        response = await client.get(f"/api/v1/news/articles/{article_id}", headers=headers)
        article = response.json()
        
        draft_data = {
            "title": article.get("title", "测试标题"),
            "content": article.get("content", "测试内容"),
            "author": "WXAI",
            "digest": article.get("summary", "测试摘要")[:100]
        }
        
        response = await client.post("/api/v1/wechat/drafts", json=draft_data, headers=headers)
        # 注意：微信草稿需要真实的微信配置，这里可能失败
        if response.status_code == 200:
            draft_id = response.json()["id"]
            print(f"✓ 微信草稿创建成功: {draft_id}")
        else:
            print(f"⊘ 微信草稿创建失败（可能需要配置微信）: {response.status_code}")
    
    @pytest.mark.asyncio
    async def test_10_check_workflow_execution(self, client: httpx.AsyncClient, headers: dict):
        """测试 10: 检查工作流执行记录"""
        response = await client.get("/api/v1/workflows/executions?page=1&page_size=10", headers=headers)
        assert response.status_code == 200
        executions = response.json()["items"]
        print(f"✓ 工作流执行记录: {len(executions)} 条")
    
    @pytest.mark.asyncio
    async def test_11_check_search_index(self, client: httpx.AsyncClient, headers: dict):
        """测试 11: 检查搜索索引"""
        response = await client.get("/api/v1/search?q=AI&page=1&page_size=10", headers=headers)
        assert response.status_code == 200
        results = response.json()["items"]
        print(f"✓ 搜索结果: {len(results)} 条")
    
    @pytest.mark.asyncio
    async def test_12_check_system_metrics(self, client: httpx.AsyncClient, headers: dict):
        """测试 12: 检查系统指标"""
        response = await client.get("/metrics", headers=headers)
        assert response.status_code == 200
        print("✓ 系统指标可访问")


if __name__ == "__main__":
    """直接运行测试"""
    import sys
    
    # 运行测试
    pytest.main([__file__, "-v", "-s"])
