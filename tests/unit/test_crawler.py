"""新闻采集引擎单元测试"""

import pytest
from unittest.mock import Mock, AsyncMock, patch
from datetime import datetime

from src.wxai.services.crawler import (
    CrawlerEngine,
    ContentCleaner,
    DeduplicationService,
    KeywordMatcher,
    NewsCrawlerService,
)
from src.wxai.models.news import NewsSource, NewsArticle
from src.wxai.schemas.news import NewsSourceCreate, NewsArticleCreate


class TestCrawlerEngine:
    """采集引擎测试"""

    @pytest.fixture
    def crawler(self):
        return CrawlerEngine()

    def test_get_random_user_agent(self, crawler):
        """测试获取随机User-Agent"""
        ua = crawler.get_random_user_agent()
        assert ua in crawler.user_agents
        assert isinstance(ua, str)

    def test_get_random_delay(self, crawler):
        """测试获取随机延迟"""
        delay = crawler.get_random_delay()
        assert crawler.delay_min <= delay <= crawler.delay_max
        assert isinstance(delay, float)


class TestContentCleaner:
    """内容清洗器测试"""

    @pytest.fixture
    def cleaner(self):
        return ContentCleaner()

    def test_html_to_markdown(self, cleaner):
        """测试HTML转Markdown"""
        from bs4 import BeautifulSoup
        
        html = """
        <h1>标题</h1>
        <p>段落内容</p>
        <a href="http://example.com">链接</a>
        """
        soup = BeautifulSoup(html, "lxml")
        markdown = cleaner._html_to_markdown(soup)
        
        assert "# 标题" in markdown
        assert "段落内容" in markdown
        assert "[链接](http://example.com)" in markdown


class TestDeduplicationService:
    """去重服务测试"""

    @pytest.fixture
    def dedup(self):
        return DeduplicationService()

    def test_compute_sha256(self, dedup):
        """测试SHA256计算"""
        text = "测试文本"
        hash1 = dedup.compute_sha256(text)
        hash2 = dedup.compute_sha256(text)
        
        assert hash1 == hash2
        assert len(hash1) == 64
        assert isinstance(hash1, str)

    def test_compute_simhash(self, dedup):
        """测试SimHash计算"""
        text1 = "这是一篇关于人工智能的文章"
        text2 = "这是一篇关于人工智能的文章"
        
        hash1 = dedup.compute_simhash(text1)
        hash2 = dedup.compute_simhash(text2)
        
        assert hash1 == hash2

    def test_hamming_distance(self, dedup):
        """测试汉明距离计算"""
        hash1 = "1000000000000000"
        hash2 = "1000000000000001"
        
        distance = dedup.hamming_distance(hash1, hash2)
        assert distance == 1

    def test_is_duplicate_by_url(self, dedup):
        """测试URL去重"""
        url_hash = "test_hash_123"
        existing_hashes = ["test_hash_123", "test_hash_456"]
        
        assert dedup.is_duplicate_by_url(url_hash, existing_hashes) is True
        assert dedup.is_duplicate_by_url("new_hash", existing_hashes) is False


class TestKeywordMatcher:
    """关键词匹配器测试"""

    @pytest.fixture
    def matcher(self):
        return KeywordMatcher()

    def test_match_any(self, matcher):
        """测试任意匹配"""
        text = "这是一篇关于人工智能和机器学习的文章"
        keywords = ["人工智能", "区块链"]
        
        matched = matcher.match_any(text, keywords)
        assert "人工智能" in matched
        assert "区块链" not in matched

    def test_match_all(self, matcher):
        """测试全部匹配"""
        text = "这是一篇关于人工智能和机器学习的文章"
        keywords = ["人工智能", "机器学习"]
        
        matched = matcher.match_all(text, keywords)
        assert len(matched) == 2
        
        keywords2 = ["人工智能", "区块链"]
        matched2 = matcher.match_all(text, keywords2)
        assert len(matched2) == 0

    def test_calculate_score(self, matcher):
        """测试得分计算"""
        score = matcher.calculate_score(2, 4)
        assert score == 0.5
        
        score = matcher.calculate_score(0, 0)
        assert score == 0.0

    def test_match(self, matcher):
        """测试关键词匹配"""
        text = "这是一篇关于人工智能的文章"
        keywords = ["人工智能", "机器学习"]
        
        matched, score = matcher.match(text, keywords, mode="any")
        assert len(matched) == 1
        assert score == 0.5


class TestNewsCrawlerService:
    """新闻采集服务测试"""

    @pytest.fixture
    def crawler_service(self):
        return NewsCrawlerService()

    @pytest.fixture
    def mock_source(self):
        """模拟数据源"""
        source = NewsSource(
            id=1,
            name="测试源",
            url="https://example.com/feed",
            source_type="rss",
            keywords=["人工智能"],
            keyword_match_mode="any",
            is_active=True,
        )
        return source

    def test_process_article(self, crawler_service, mock_source):
        """测试文章处理"""
        article_data = {
            "original_url": "https://example.com/article/1",
            "original_title": "测试文章标题",
            "title": "测试文章标题",
            "content": "这是一篇测试文章的内容",
            "author": "测试作者",
            "publish_time": datetime.utcnow(),
            "images": ["https://example.com/image.jpg"],
            "cover_image": "https://example.com/cover.jpg",
        }
        
        article = crawler_service.process_article(article_data, mock_source)
        
        assert article is not None
        assert article.source_id == mock_source.id
        assert article.title == article_data["title"]
        assert article.content == article_data["content"]
        assert article.url_hash is not None
        assert article.title_hash is not None
