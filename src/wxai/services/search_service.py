"""搜索服务 - ES索引管理和搜索"""

import asyncio
from datetime import datetime
from typing import List, Dict, Any, Optional, Tuple
from elasticsearch import AsyncElasticsearch
from elasticsearch.helpers import async_bulk
from elasticsearch.exceptions import ConnectionError, TransportError
import numpy as np
from sentence_transformers import SentenceTransformer
import structlog

from wxai.core.config import settings
from wxai.core.circuit_breaker import circuit_breaker, CircuitBreakerError

logger = structlog.get_logger(__name__)


def retry_on_es_error(max_retries: int = 3, backoff_factor: float = 1.0):
    """ES操作重试装饰器"""
    def decorator(func):
        async def wrapper(*args, **kwargs):
            last_error = None
            for attempt in range(max_retries):
                try:
                    return await func(*args, **kwargs)
                except (ConnectionError, TransportError) as e:
                    last_error = e
                    if attempt < max_retries - 1:
                        wait_time = backoff_factor * (2 ** attempt)
                        logger.warning(
                            "ES operation failed, retrying",
                            function=func.__name__,
                            attempt=attempt + 1,
                            max_retries=max_retries,
                            wait_time=wait_time,
                            error=str(e)
                        )
                        await asyncio.sleep(wait_time)
                    else:
                        logger.error(
                            "ES operation failed after retries",
                            function=func.__name__,
                            max_retries=max_retries,
                            error=str(e)
                        )
                        raise
            raise last_error
        return wrapper
    return decorator


class ElasticsearchService:
    """Elasticsearch服务"""

    def __init__(self):
        self.client: Optional[AsyncElasticsearch] = None
        self.embedding_model: Optional[SentenceTransformer] = None
        self._initialized = False
        self._use_ik = True  # 默认使用 IK 分词器

    async def initialize(self):
        """初始化ES客户端和嵌入模型"""
        if self._initialized:
            return

        # 初始化ES客户端
        self.client = AsyncElasticsearch(
            hosts=[settings.ELASTICSEARCH_URL],
            verify_certs=False,
            ssl_show_warn=False
        )

        # 检查 IK 分词器插件
        try:
            plugins = await self.client.cat.plugins(format='json')
            plugin_names = [p['component'] for p in plugins]
            if 'analysis-ik' not in plugin_names:
                logger.warning("IK analyzer plugin not found, Chinese text analysis may not work properly")
                # 降级使用标准分词器
                self._use_ik = False
            else:
                self._use_ik = True
                logger.info("IK analyzer plugin found")
        except Exception as e:
            logger.warning("Failed to check IK plugin", error=str(e))
            self._use_ik = False

        # 初始化嵌入模型
        self.embedding_model = SentenceTransformer(settings.EMBEDDING_MODEL)

        self._initialized = True
        logger.info("Elasticsearch service initialized", model=settings.EMBEDDING_MODEL, use_ik=self._use_ik)

    async def close(self):
        """关闭连接"""
        if self.client:
            await self.client.close()
        self._initialized = False

    async def ensure_index_exists(self, index_name: str, mapping: Dict[str, Any]):
        """确保索引存在"""
        if not await self.client.indices.exists(index=index_name):
            await self.client.indices.create(index=index_name, body={"mappings": mapping})
            logger.info("Index created", index=index_name)

    @retry_on_es_error(max_retries=3, backoff_factor=1.0)
    async def create_blog_index(self):
        """创建博客索引"""
        analyzer = "ik_max_word" if self._use_ik else "standard"
        mapping = {
            "properties": {
                "title": {"type": "text", "analyzer": analyzer},
                "content": {"type": "text", "analyzer": analyzer},
                "author": {"type": "keyword"},
                "category": {"type": "keyword"},
                "tags": {"type": "keyword"},
                "status": {"type": "keyword"},
                "created_at": {"type": "date"},
                "updated_at": {"type": "date"},
                "view_count": {"type": "integer"},
                "content_vector": {
                    "type": "dense_vector",
                    "dims": settings.VECTOR_DIMENSIONS,
                    "index": True,
                    "similarity": "cosine"
                }
            }
        }
        await self.ensure_index_exists("blogs", mapping)

    @retry_on_es_error(max_retries=3, backoff_factor=1.0)
    async def create_project_index(self):
        """创建项目索引"""
        analyzer = "ik_max_word" if self._use_ik else "standard"
        mapping = {
            "properties": {
                "title": {"type": "text", "analyzer": analyzer},
                "description": {"type": "text", "analyzer": analyzer},
                "author": {"type": "keyword"},
                "tech_stack": {"type": "keyword"},
                "status": {"type": "keyword"},
                "is_featured": {"type": "boolean"},
                "github_url": {"type": "keyword"},
                "demo_url": {"type": "keyword"},
                "created_at": {"type": "date"},
                "updated_at": {"type": "date"},
                "star_count": {"type": "integer"},
                "content_vector": {
                    "type": "dense_vector",
                    "dims": settings.VECTOR_DIMENSIONS,
                    "index": True,
                    "similarity": "cosine"
                }
            }
        }
        await self.ensure_index_exists("projects", mapping)

    @retry_on_es_error(max_retries=3, backoff_factor=1.0)
    async def create_news_index(self):
        """创建新闻索引"""
        analyzer = "ik_max_word" if self._use_ik else "standard"
        mapping = {
            "properties": {
                "title": {"type": "text", "analyzer": analyzer},
                "content": {"type": "text", "analyzer": analyzer},
                "author": {"type": "keyword"},
                "source": {"type": "keyword"},
                "source_url": {"type": "keyword"},
                "status": {"type": "keyword"},
                "created_at": {"type": "date"},
                "published_at": {"type": "date"},
                "content_vector": {
                    "type": "dense_vector",
                    "dims": settings.VECTOR_DIMENSIONS,
                    "index": True,
                    "similarity": "cosine"
                }
            }
        }
        await self.ensure_index_exists("news", mapping)

    @retry_on_es_error(max_retries=3, backoff_factor=1.0)
    async def create_suggestion_index(self):
        """创建搜索建议索引"""
        analyzer = "ik_max_word" if self._use_ik else "standard"
        mapping = {
            "properties": {
                "keyword": {
                    "type": "text",
                    "analyzer": analyzer,
                    "fields": {
                        "suggest": {
                            "type": "completion",
                            "analyzer": analyzer
                        }
                    }
                },
                "category": {"type": "keyword"},
                "search_count": {"type": "integer"},
                "click_count": {"type": "integer"}
            }
        }
        await self.ensure_index_exists("search_suggestions", mapping)

    async def index_document(
        self,
        index_name: str,
        doc_id: str,
        document: Dict[str, Any],
        vectorize: bool = True
    ):
        """索引单个文档"""
        if vectorize and self.embedding_model:
            # 生成嵌入向量
            text_to_embed = document.get("title", "") + " " + document.get("content", "")
            vector = self.embedding_model.encode(text_to_embed).tolist()
            document["content_vector"] = vector

        await self.client.index(index=index_name, id=doc_id, body=document)
        logger.debug("Document indexed", index=index_name, doc_id=doc_id)

    async def bulk_index(
        self,
        index_name: str,
        documents: List[Tuple[str, Dict[str, Any]]],
        vectorize: bool = True
    ):
        """批量索引文档"""
        if not documents:
            return

        actions = []
        for doc_id, document in documents:
            if vectorize and self.embedding_model:
                text_to_embed = document.get("title", "") + " " + document.get("content", "")
                vector = self.embedding_model.encode(text_to_embed).tolist()
                document["content_vector"] = vector

            actions.append({
                "_index": index_name,
                "_id": doc_id,
                "_source": document
            })

        success, failed = await async_bulk(self.client, actions)
        logger.info("Bulk index completed", index=index_name, success=success, failed=len(failed))

    @circuit_breaker(failure_threshold=5, recovery_timeout=60.0, expected_exception=(ConnectionError, TransportError))
    @retry_on_es_error(max_retries=3, backoff_factor=1.0)
    async def full_text_search(
        self,
        index_names: List[str],
        query: str,
        filters: Optional[Dict[str, Any]] = None,
        sort: Optional[List[str]] = None,
        page: int = 1,
        page_size: int = 10
    ) -> Tuple[List[Dict[str, Any]], int]:
        """全文搜索（BM25）"""
        search_body = {
            "query": {
                "bool": {
                    "must": [
                        {
                            "multi_match": {
                                "query": query,
                                "fields": ["title^2", "content"],
                                "type": "best_fields"
                            }
                        }
                    ]
                }
            },
            "highlight": {
                "fields": {
                    "title": {},
                    "content": {"fragment_size": 150, "number_of_fragments": 3}
                }
            },
            "from": (page - 1) * page_size,
            "size": page_size
        }

        # 添加过滤条件
        if filters:
            search_body["query"]["bool"]["filter"] = []
            for field, value in filters.items():
                if isinstance(value, dict):
                    # 范围查询（如 {"gte": "...", "lte": "..."}）
                    search_body["query"]["bool"]["filter"].append({"range": {field: value}})
                else:
                    # 精确匹配
                    search_body["query"]["bool"]["filter"].append({"term": {field: value}})

        # 添加排序
        if sort:
            search_body["sort"] = sort

        response = await self.client.search(index=index_names, body=search_body)
        hits = response["hits"]
        total = hits["total"]["value"]
        results = []

        for hit in hits["hits"]:
            result = hit["_source"]
            result["_score"] = hit["_score"]
            result["highlight"] = hit.get("highlight", {})
            results.append(result)

        return results, total

    @circuit_breaker(failure_threshold=5, recovery_timeout=60.0, expected_exception=(ConnectionError, TransportError))
    @retry_on_es_error(max_retries=3, backoff_factor=1.0)
    async def vector_search(
        self,
        index_names: List[str],
        query: str,
        filters: Optional[Dict[str, Any]] = None,
        k: int = 10,
        min_score: float = 0.7
    ) -> List[Dict[str, Any]]:
        """向量搜索"""
        # 生成查询向量
        query_vector = self.embedding_model.encode(query).tolist()

        search_body = {
            "query": {
                "bool": {
                    "must": [
                        {
                            "script_score": {
                                "query": {"match_all": {}},
                                "script": {
                                    "source": "cosineSimilarity(params.query_vector, 'content_vector') + 1.0",
                                    "params": {"query_vector": query_vector}
                                }
                            }
                        }
                    ],
                    "filter": []
                }
            },
            "min_score": min_score,
            "size": k
        }

        # 添加过滤条件
        if filters:
            for field, value in filters.items():
                if isinstance(value, dict):
                    search_body["query"]["bool"]["filter"].append({"range": {field: value}})
                else:
                    search_body["query"]["bool"]["filter"].append({"term": {field: value}})

        response = await self.client.search(index=index_names, body=search_body)
        hits = response["hits"]
        results = []

        for hit in hits["hits"]:
            result = hit["_source"]
            result["_score"] = hit["_score"]
            results.append(result)

        return results

    async def hybrid_search(
        self,
        index_names: List[str],
        query: str,
        filters: Optional[Dict[str, Any]] = None,
        sort: Optional[List[str]] = None,
        page: int = 1,
        page_size: int = 10,
        vector_weight: float = 0.5,
        k: int = 20
    ) -> Tuple[List[Dict[str, Any]], int]:
        """混合搜索（BM25 + 向量）"""
        # 并行执行BM25和向量搜索
        bm25_task = self.full_text_search(
            index_names, query, filters, sort, page=1, page_size=k
        )
        vector_task = self.vector_search(index_names, query, filters, k=k)

        bm25_result, vector_results = await asyncio.gather(bm25_task, vector_task)
        bm25_results, bm25_total = bm25_result

        # RRF融合
        fused_results = self._reciprocal_rank_fusion(
            bm25_results, vector_results, weight_vector=vector_weight
        )

        # 分页
        start = (page - 1) * page_size
        end = start + page_size
        paginated_results = fused_results[start:end]

        return paginated_results, bm25_total

    def _reciprocal_rank_fusion(
        self,
        results1: List[Dict[str, Any]],
        results2: List[Dict[str, Any]],
        k: int = 60,
        weight_vector: float = 0.5
    ) -> List[Dict[str, Any]]:
        """Reciprocal Rank Fusion算法"""
        scores = {}

        # 处理第一个结果集
        for rank, result in enumerate(results1, 1):
            doc_id = result.get("id") or result.get("_id")
            if doc_id not in scores:
                scores[doc_id] = {"result": result, "score": 0}
            scores[doc_id]["score"] += (1 - weight_vector) * (1 / (k + rank))

        # 处理第二个结果集
        for rank, result in enumerate(results2, 1):
            doc_id = result.get("id") or result.get("_id")
            if doc_id not in scores:
                scores[doc_id] = {"result": result, "score": 0}
            scores[doc_id]["score"] += weight_vector * (1 / (k + rank))

        # 按分数排序
        sorted_results = sorted(
            scores.values(),
            key=lambda x: x["score"],
            reverse=True
        )

        return [item["result"] for item in sorted_results]

    async def delete_document(self, index_name: str, doc_id: str):
        """删除文档"""
        await self.client.delete(index=index_name, id=doc_id)
        logger.debug("Document deleted", index=index_name, doc_id=doc_id)

    async def update_document(self, index_name: str, doc_id: str, document: Dict[str, Any]):
        """更新文档"""
        if self.embedding_model:
            text_to_embed = document.get("title", "") + " " + document.get("content", "")
            vector = self.embedding_model.encode(text_to_embed).tolist()
            document["content_vector"] = vector

        await self.client.index(index=index_name, id=doc_id, body=document)
        logger.debug("Document updated", index=index_name, doc_id=doc_id)

    async def get_suggestions(self, prefix: str, limit: int = 10) -> List[str]:
        """获取搜索建议"""
        search_body = {
            "suggest": {
                "keyword_suggest": {
                    "prefix": prefix,
                    "completion": {
                        "field": "keyword.suggest",
                        "size": limit
                    }
                }
            }
        }

        response = await self.client.search(index="search_suggestions", body=search_body)
        suggestions = []

        for suggestion in response["suggest"]["keyword_suggest"][0]["options"]:
            suggestions.append(suggestion["text"])

        return suggestions

    async def add_suggestion(self, keyword: str, category: Optional[str] = None):
        """添加搜索建议"""
        document = {
            "keyword": keyword,
            "category": category,
            "search_count": 1,
            "click_count": 0
        }
        await self.client.index(
            index="search_suggestions",
            id=keyword,
            body=document,
            op_type="create"  # 仅当不存在时创建
        )

    async def increment_suggestion_count(self, keyword: str, field: str = "search_count"):
        """增加建议计数"""
        await self.client.update(
            index="search_suggestions",
            id=keyword,
            body={"script": {"source": f"ctx._source.{field} += 1"}}
        )


# 全局实例
es_service = ElasticsearchService()
