"""内容管理 API 集成测试"""

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession


@pytest.mark.asyncio
async def test_create_category(async_client: AsyncClient, db: AsyncSession, auth_headers: dict):
    """测试创建分类"""
    response = await async_client.post(
        "/api/v1/blogs/categories",
        json={
            "name": "技术",
            "slug": "tech",
            "description": "技术相关文章"
        },
        headers=auth_headers
    )
    assert response.status_code == 200
    data = response.json()
    assert data["name"] == "技术"
    assert data["slug"] == "tech"


@pytest.mark.asyncio
async def test_get_categories(async_client: AsyncClient):
    """测试获取分类列表"""
    response = await async_client.get("/api/v1/blogs/categories")
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)


@pytest.mark.asyncio
async def test_create_tag(async_client: AsyncClient, db: AsyncSession, auth_headers: dict):
    """测试创建标签"""
    response = await async_client.post(
        "/api/v1/blogs/tags",
        json={
            "name": "Python",
            "slug": "python",
            "description": "Python 编程语言"
        },
        headers=auth_headers
    )
    assert response.status_code == 200
    data = response.json()
    assert data["name"] == "Python"
    assert data["slug"] == "python"


@pytest.mark.asyncio
async def test_get_tags(async_client: AsyncClient):
    """测试获取标签列表"""
    response = await async_client.get("/api/v1/blogs/tags")
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)


@pytest.mark.asyncio
async def test_create_blog(async_client: AsyncClient, db: AsyncSession, auth_headers: dict):
    """测试创建博客"""
    response = await async_client.post(
        "/api/v1/blogs",
        json={
            "title": "测试文章",
            "slug": "test-article",
            "content": "这是一篇测试文章的内容",
            "excerpt": "测试摘要",
            "category_ids": [],
            "tag_ids": []
        },
        headers=auth_headers
    )
    assert response.status_code == 200
    data = response.json()
    assert data["title"] == "测试文章"
    assert data["slug"] == "test-article"
    assert data["status"] == "draft"
    assert data["reading_time"] >= 1


@pytest.mark.asyncio
async def test_get_blogs(async_client: AsyncClient):
    """测试获取博客列表"""
    response = await async_client.get("/api/v1/blogs")
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)


@pytest.mark.asyncio
async def test_create_project(async_client: AsyncClient, db: AsyncSession, auth_headers: dict):
    """测试创建项目"""
    response = await async_client.post(
        "/api/v1/projects",
        json={
            "title": "测试项目",
            "slug": "test-project",
            "description": "这是一个测试项目",
            "tech_stack": ["Python", "FastAPI"],
            "status": "planning"
        },
        headers=auth_headers
    )
    assert response.status_code == 200
    data = response.json()
    assert data["title"] == "测试项目"
    assert data["slug"] == "test-project"
    assert data["tech_stack"] == ["Python", "FastAPI"]


@pytest.mark.asyncio
async def test_get_projects(async_client: AsyncClient):
    """测试获取项目列表"""
    response = await async_client.get("/api/v1/projects")
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)


@pytest.mark.asyncio
async def test_create_page(async_client: AsyncClient, db: AsyncSession, auth_headers: dict):
    """测试创建页面"""
    response = await async_client.post(
        "/api/v1/pages",
        json={
            "title": "关于",
            "slug": "about",
            "page_type": "about",
            "content": {"intro": "这是关于页面"},
            "is_published": False
        },
        headers=auth_headers
    )
    assert response.status_code == 200
    data = response.json()
    assert data["title"] == "关于"
    assert data["slug"] == "about"
    assert data["page_type"] == "about"


@pytest.mark.asyncio
async def test_get_pages(async_client: AsyncClient):
    """测试获取页面列表"""
    response = await async_client.get("/api/v1/pages")
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)


@pytest.mark.asyncio
async def test_invalid_github_url(async_client: AsyncClient, db: AsyncSession, auth_headers: dict):
    """测试无效的 GitHub URL"""
    response = await async_client.post(
        "/api/v1/projects",
        json={
            "title": "测试项目",
            "slug": "test-project-invalid",
            "description": "测试",
            "tech_stack": [],
            "github_url": "https://gitlab.com/user/repo",
            "status": "planning"
        },
        headers=auth_headers
    )
    assert response.status_code == 400
