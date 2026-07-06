"""搜索服务单元测试"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from elasticsearch import AsyncElasticsearch

from wxai.services.search_service import ElasticsearchService


@pytest.fixture
async def es_service():
    """ES服务fixture"""
    service = ElasticsearchService()
    await service.initialize()
    yield service
    await service.close()


@pytest.mark.asyncio
async def test_es_initialization(es_service):
    """测试ES初始化"""
    assert es_service.client is not None
    assert es_service.embedding_model is not None
    assert es_service._initialized is True


@pytest.mark.asyncio
async def test_create_blog_index(es_service):
    """测试创建博客索引"""
    with patch.object(es_service.client.indices, 'exists', return_value=False):
        with patch.object(es_service.client.indices, 'create') as mock_create:
            await es_service.create_blog_index()
            mock_create.assert_called_once()


@pytest.mark.asyncio
async def test_full_text_search(es_service):
    """测试全文搜索"""
    mock_response = {
        "hits": {
            "total": {"value": 1},
            "hits": [
                {
                    "_source": {
                        "id": "1",
                        "title": "测试标题",
                        "content": "测试内容",
                        "content_type": "blog"
                    },
                    "_score": 1.0,
                    "highlight": {
                        "title": ["<em>测试</em>标题"]
                    }
                }
            ]
        }
    }
    
    with patch.object(es_service.client, 'search', return_value=mock_response):
        results, total = await es_service.full_text_search(
            index_names=["blogs"],
            query="测试",
            page=1,
            page_size=10
        )
        
        assert total == 1
        assert len(results) == 1
        assert results[0]["title"] == "测试标题"


@pytest.mark.asyncio
async def test_vector_search(es_service):
    """测试向量搜索"""
    mock_response = {
        "hits": {
            "total": {"value": 1},
            "hits": [
                {
                    "_source": {
                        "id": "1",
                        "title": "测试标题",
                        "content": "测试内容"
                    },
                    "_score": 0.9
                }
            ]
        }
    }
    
    with patch.object(es_service.client, 'search', return_value=mock_response):
        results = await es_service.vector_search(
            index_names=["blogs"],
            query="测试",
            k=10
        )
        
        assert len(results) == 1
        assert results[0]["title"] == "测试标题"


@pytest.mark.asyncio
async def test_rrf_fusion(es_service):
    """测试RRF融合算法"""
    results1 = [
        {"id": "1", "title": "标题1"},
        {"id": "2", "title": "标题2"},
        {"id": "3", "title": "标题3"}
    ]
    
    results2 = [
        {"id": "2", "title": "标题2"},
        {"id": "1", "title": "标题1"},
        {"id": "4", "title": "标题4"}
    ]
    
    fused = es_service._reciprocal_rank_fusion(results1, results2, weight_vector=0.5)
    
    assert len(fused) == 4
    # ID 1和2应该排在前面，因为它们在两个结果集中都出现了
    assert fused[0]["id"] in ["1", "2"]
    assert fused[1]["id"] in ["1", "2"]


@pytest.mark.asyncio
async def test_get_suggestions(es_service):
    """测试搜索建议"""
    mock_response = {
        "suggest": {
            "keyword_suggest": [
                {
                    "options": [
                        {"text": "测试建议1"},
                        {"text": "测试建议2"}
                    ]
                }
            ]
        }
    }
    
    with patch.object(es_service.client, 'search', return_value=mock_response):
        suggestions = await es_service.get_suggestions("测试", limit=10)
        
        assert len(suggestions) == 2
        assert "测试建议1" in suggestions
