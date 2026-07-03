"""新闻采集引擎服务"""

import asyncio
import hashlib
import random
from datetime import datetime
from typing import Optional, List, Dict, Any
from urllib.parse import urljoin, urlparse

import httpx
from bs4 import BeautifulSoup
import trafilatura
from readability_lxml import Document
from crawl4ai import AsyncWebCrawler
from playwright.async_api import async_playwright
import structlog

from src.wxai.core.config import settings
from src.wxai.models.news import NewsSource, NewsArticle
from src.wxai.db.session import async_session_maker

logger = structlog.get_logger(__name__)


class CrawlerEngine:
    """采集引擎 - 封装多种采集方式"""

    def __init__(self):
        self.user_agents = settings.crawler_user_agents
        self.timeout = settings.crawler_timeout
        self.max_retries = settings.crawler_max_retries
        self.delay_min = settings.crawler_request_delay_min
        self.delay_max = settings.crawler_request_delay_max
        self.stealth_mode = settings.crawler_stealth_mode
        self.headless = settings.crawler_headless

    def get_random_user_agent(self) -> str:
        """获取随机User-Gent"""
        return random.choice(self.user_agents)

    def get_random_delay(self) -> float:
        """获取随机延迟"""
        return random.uniform(self.delay_min, self.delay_max)

    async def fetch_html(
        self,
        url: str,
        headers: Optional[Dict[str, str]] = None,
        use_playwright: bool = False,
    ) -> Optional[str]:
        """
        获取HTML内容
        
        Args:
            url: 目标URL
            headers: 自定义请求头
            use_playwright: 是否使用Playwright（用于动态渲染页面）
        """
        if use_playwright:
            return await self._fetch_with_playwright(url, headers)
        else:
            return await self._fetch_with_httpx(url, headers)

    async def _fetch_with_httpx(
        self, url: str, headers: Optional[Dict[str, str]] = None
    ) -> Optional[str]:
        """使用httpx获取静态页面"""
        default_headers = {
            "User-Agent": self.get_random_user_agent(),
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.5",
            "Accept-Encoding": "gzip, deflate",
            "Connection": "keep-alive",
        }
        if headers:
            default_headers.update(headers)

        for attempt in range(self.max_retries):
            try:
                async with httpx.AsyncClient(timeout=self.timeout) as client:
                    response = await client.get(url, headers=default_headers, follow_redirects=True)
                    response.raise_for_status()
                    
                    # 随机延迟
                    await asyncio.sleep(self.get_random_delay())
                    
                    return response.text
            except Exception as e:
                if attempt == self.max_retries - 1:
                    raise
                await asyncio.sleep(2 ** attempt)  # 指数退避

        return None

    async def _fetch_with_playwright(
        self, url: str, headers: Optional[Dict[str, str]] = None
    ) -> Optional[str]:
        """使用Playwright获取动态渲染页面"""
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=self.headless)
            context = await browser.new_context(
                user_agent=self.get_random_user_agent(),
                stealth=self.stealth_mode,
            )
            page = await context.new_page()
            
            try:
                await page.goto(url, wait_until="networkidle", timeout=self.timeout * 1000)
                await asyncio.sleep(self.get_random_delay())
                content = await page.content()
                return content
            finally:
                await context.close()
                await browser.close()

    async def crawl_with_crawl4ai(self, url: str) -> Optional[Dict[str, Any]]:
        """使用Crawl4AI采集"""
        async with AsyncWebCrawler(verbose=False) as crawler:
            result = await crawler.arun(
                url=url,
                word_count_threshold=10,
                bypass_cache=True,
                headless=self.headless,
            )
            
            if result.success:
                return {
                    "html": result.html,
                    "markdown": result.markdown,
                    "cleaned_html": result.cleaned_html,
                    "media": result.media,
                    "links": result.links,
                    "metadata": result.metadata,
                }
            return None


class ContentCleaner:
    """内容清洗器 - 提取正文并转换为Markdown"""

    def __init__(self):
        pass

    def extract_with_trafilatura(self, html: str, url: str = "") -> Optional[Dict[str, Any]]:
        """使用trafilatura提取内容"""
        try:
            content = trafilatura.extract(
                html,
                url=url,
                include_comments=False,
                include_tables=True,
                no_fallback=False,
                favor_precision=True,
            )
            
            if content:
                return {
                    "content": content,
                    "method": "trafilatura",
                }
            return None
        except Exception as e:
            logger.error("Trafilatura extraction failed", error=str(e))
            return None

    def extract_with_readability(self, html: str) -> Optional[Dict[str, Any]]:
        """使用Readability提取内容"""
        try:
            doc = Document(html)
            content = doc.summary()
            
            if content:
                # 转换为Markdown
                soup = BeautifulSoup(content, "lxml")
                markdown = self._html_to_markdown(soup)
                
                return {
                    "content": markdown,
                    "title": doc.title(),
                    "method": "readability",
                }
            return None
        except Exception as e:
            logger.error("Readability extraction failed", error=str(e))
            return None

    def extract_with_newspaper4k(self, html: str, url: str) -> Optional[Dict[str, Any]]:
        """使用newspaper4k提取内容"""
        try:
            from newspaper import Article
            article = Article(url)
            article.set_html(html)
            article.parse()
            
            return {
                "content": article.text,
                "title": article.title,
                "authors": article.authors,
                "publish_date": article.publish_date,
                "top_image": article.top_image,
                "images": list(article.images),
                "method": "newspaper4k",
            }
        except Exception as e:
            logger.error("Newspaper4k extraction failed", error=str(e))
            return None

    def _html_to_markdown(self, soup: BeautifulSoup) -> str:
        """将HTML转换为Markdown（简化版）"""
        markdown_lines = []
        
        for tag in soup.find_all(True):
            if tag.name == "h1":
                markdown_lines.append(f"# {tag.get_text().strip()}\n")
            elif tag.name == "h2":
                markdown_lines.append(f"## {tag.get_text().strip()}\n")
            elif tag.name == "h3":
                markdown_lines.append(f"### {tag.get_text().strip()}\n")
            elif tag.name == "p":
                markdown_lines.append(f"{tag.get_text().strip()}\n")
            elif tag.name == "a":
                text = tag.get_text().strip()
                href = tag.get("href", "")
                markdown_lines.append(f"[{text}]({href})")
            elif tag.name == "img":
                src = tag.get("src", "")
                alt = tag.get("alt", "")
                markdown_lines.append(f"![{alt}]({src})")
            elif tag.name in ["ul", "ol"]:
                for li in tag.find_all("li", recursive=False):
                    prefix = "-" if tag.name == "ul" else "1."
                    markdown_lines.append(f"{prefix} {li.get_text().strip()}")
            elif tag.name == "blockquote":
                markdown_lines.append(f"> {tag.get_text().strip()}")
            elif tag.name == "code":
                markdown_lines.append(f"`{tag.get_text().strip()}`")
            elif tag.name == "pre":
                code = tag.get_text().strip()
                markdown_lines.append(f"```\n{code}\n```")
        
        return "\n".join(markdown_lines)

    def clean_content(self, html: str, url: str) -> Dict[str, Any]:
        """清洗内容 - 尝试多种方法"""
        # 优先使用newspaper4k（信息最全）
        result = self.extract_with_newspaper4k(html, url)
        if result and result["content"]:
            return result
        
        # 其次使用trafilatura（速度快）
        result = self.extract_with_trafilatura(html, url)
        if result and result["content"]:
            return result
        
        # 最后使用readability（兜底）
        result = self.extract_with_readability(html)
        if result and result["content"]:
            return result
        
        return {"content": "", "method": "failed"}


class DeduplicationService:
    """去重服务 - 基于SimHash和MinHash"""

    def __init__(self):
        self.simhash_threshold = settings.crawler_simhash_threshold
        self.minhash_threshold = settings.crawler_minhash_threshold

    def compute_sha256(self, text: str) -> str:
        """计算SHA256哈希"""
        return hashlib.sha256(text.encode("utf-8")).hexdigest()

    def compute_simhash(self, text: str) -> str:
        """计算SimHash（简化版）"""
        # 这里使用简化的SimHash实现
        # 生产环境建议使用simhash库
        words = text.lower().split()
        word_count = {}
        
        for word in words:
            if len(word) > 3:  # 忽略短词
                word_count[word] = word_count.get(word, 0) + 1
        
        # 简化：使用词频的哈希
        hash_value = 0
        for word, count in word_count.items():
            word_hash = int(hashlib.md5(word.encode()).hexdigest(), 16)
            hash_value ^= word_hash * count
        
        return str(hash_value)

    def hamming_distance(self, hash1: str, hash2: str) -> int:
        """计算汉明距离"""
        h1 = int(hash1)
        h2 = int(hash2)
        xor = h1 ^ h2
        distance = 0
        while xor:
            distance += 1
            xor &= xor - 1
        return distance

    def is_duplicate_by_url(self, url_hash: str, existing_hashes: List[str]) -> bool:
        """基于URL哈希去重"""
        return url_hash in existing_hashes

    def is_duplicate_by_title(self, title_hash: str, existing_hashes: List[str]) -> bool:
        """基于标题哈希去重"""
        return title_hash in existing_hashes

    def is_duplicate_by_content(
        self, content_hash: str, existing_hashes: List[str]
    ) -> bool:
        """基于内容SimHash去重"""
        for existing_hash in existing_hashes:
            if existing_hash and self.hamming_distance(content_hash, existing_hash) < self.simhash_threshold:
                return True
        return False


class KeywordMatcher:
    """关键词匹配服务"""

    def __init__(self):
        pass

    def match_any(self, text: str, keywords: List[str]) -> List[str]:
        """匹配任意关键词"""
        matched = []
        text_lower = text.lower()
        for keyword in keywords:
            if keyword.lower() in text_lower:
                matched.append(keyword)
        return matched

    def match_all(self, text: str, keywords: List[str]) -> List[str]:
        """匹配所有关键词"""
        matched = []
        text_lower = text.lower()
        for keyword in keywords:
            if keyword.lower() in text_lower:
                matched.append(keyword)
        return matched if len(matched) == len(keywords) else []

    def match_exact(self, text: str, keywords: List[str]) -> List[str]:
        """精确匹配"""
        matched = []
        text_lower = text.lower()
        for keyword in keywords:
            if keyword.lower() == text_lower or f" {keyword.lower()} " in f" {text_lower} ":
                matched.append(keyword)
        return matched

    def calculate_score(self, matched_count: int, total_keywords: int) -> float:
        """计算匹配得分"""
        if total_keywords == 0:
            return 0.0
        return matched_count / total_keywords

    def match(
        self, text: str, keywords: List[str], mode: str = "any"
    ) -> tuple[List[str], float]:
        """关键词匹配"""
        if not keywords:
            return [], 0.0

        if mode == "any":
            matched = self.match_any(text, keywords)
        elif mode == "all":
            matched = self.match_all(text, keywords)
        elif mode == "exact":
            matched = self.match_exact(text, keywords)
        else:
            matched = []

        score = self.calculate_score(len(matched), len(keywords))
        return matched, score


class NewsCrawlerService:
    """新闻采集服务 - 整合所有组件"""

    def __init__(self):
        self.crawler = CrawlerEngine()
        self.cleaner = ContentCleaner()
        self.dedup = DeduplicationService()
        self.matcher = KeywordMatcher()

    async def crawl_source(self, source: NewsSource) -> List[Dict[str, Any]]:
        """采集单个数据源"""
        results = []
        
        try:
            # 根据数据源类型选择采集方式
            if source.source_type == "rss":
                results = await self._crawl_rss(source)
            elif source.source_type == "html":
                results = await self._crawl_html(source)
            elif source.source_type == "api":
                results = await self._crawl_api(source)
            
            # 更新数据源统计
            source.success_count += len(results)
            source.last_crawl_time = datetime.utcnow()
            source.last_error = None
            
        except Exception as e:
            source.failure_count += 1
            source.last_error = str(e)
            raise
        
        return results

    async def _crawl_rss(self, source: NewsSource) -> List[Dict[str, Any]]:
        """采集RSS源"""
        import feedparser
        
        feed = feedparser.parse(source.url)
        articles = []
        
        for entry in feed.entries[:50]:  # 限制每源最多50条
            url = entry.get("link", "")
            title = entry.get("title", "")
            
            # 获取文章内容
            html = await self.crawler.fetch_html(url)
            if not html:
                continue
            
            # 清洗内容
            cleaned = self.cleaner.clean_content(html, url)
            
            articles.append({
                "original_url": url,
                "original_title": title,
                "title": cleaned.get("title", title),
                "content": cleaned.get("content", ""),
                "author": ", ".join(cleaned.get("authors", [])),
                "publish_time": cleaned.get("publish_date"),
                "images": cleaned.get("images", []),
                "cover_image": cleaned.get("top_image"),
            })
        
        return articles

    async def _crawl_html(self, source: NewsSource) -> List[Dict[str, Any]]:
        """采集HTML页面"""
        html = await self.crawler.fetch_html(source.url, use_playwright=True)
        if not html:
            return []
        
        # 使用Crawl4AI提取
        result = await self.crawler.crawl_with_crawl4ai(source.url)
        if result:
            return [{
                "original_url": source.url,
                "original_title": result.get("metadata", {}).get("title", ""),
                "title": result.get("metadata", {}).get("title", ""),
                "content": result.get("markdown", ""),
                "author": None,
                "publish_time": None,
                "images": [m.get("src", "") for m in result.get("media", [])],
                "cover_image": None,
            }]
        
        return []

    async def _crawl_api(self, source: NewsSource) -> List[Dict[str, Any]]:
        """采集API源"""
        # TODO: 实现API采集
        return []

    async def process_article(
        self, article_data: Dict[str, Any], source: NewsSource
    ) -> Optional[NewsArticle]:
        """处理单篇文章"""
        # 计算哈希
        url_hash = self.dedup.compute_sha256(article_data["original_url"])
        title_hash = self.dedup.compute_sha256(article_data["title"])
        content_hash = self.dedup.compute_simhash(article_data["content"])
        
        # 关键词匹配
        matched_keywords = []
        keyword_score = 0.0
        if source.keywords:
            text_to_match = f"{article_data['title']} {article_data['content']}"
            matched_keywords, keyword_score = self.matcher.match(
                text_to_match, source.keywords, source.keyword_match_mode
            )
        
        # 创建文章对象
        article = NewsArticle(
            source_id=source.id,
            original_url=article_data["original_url"],
            original_title=article_data["original_title"],
            title=article_data["title"],
            content=article_data["content"],
            author=article_data.get("author"),
            publish_time=article_data.get("publish_time"),
            images=article_data.get("images"),
            cover_image=article_data.get("cover_image"),
            url_hash=url_hash,
            title_hash=title_hash,
            content_hash=content_hash,
            matched_keywords=matched_keywords,
            keyword_score=keyword_score,
            status="pending",
        )
        
        return article
