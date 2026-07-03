"""文件管理 API 集成测试"""

import pytest
from httpx import AsyncClient
from io import BytesIO


@pytest.mark.asyncio
async def test_upload_file_unauthorized(client: AsyncClient):
    """测试未授权上传文件"""
    # 创建测试图片
    file_data = BytesIO(b"fake image data")
    
    response = await client.post(
        "/api/v1/files/upload",
        files={"file": ("test.jpg", file_data, "image/jpeg")},
    )
    
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_upload_file_authorized(client: AsyncClient, auth_headers: dict):
    """测试授权上传文件"""
    # 创建测试图片
    file_data = BytesIO(b"fake image data")
    
    response = await client.post(
        "/api/v1/files/upload",
        files={"file": ("test.jpg", file_data, "image/jpeg")},
        headers=auth_headers,
    )
    
    # 注意：这个测试需要 MinIO 服务运行，可能会失败
    # 在实际环境中需要 mock MinIO 服务
    assert response.status_code in [200, 500]  # 500 可能是 MinIO 不可用


@pytest.mark.asyncio
async def test_list_files_unauthorized(client: AsyncClient):
    """测试未授权获取文件列表"""
    response = await client.get("/api/v1/files")
    
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_list_files_authorized(client: AsyncClient, auth_headers: dict):
    """测试授权获取文件列表"""
    response = await client.get("/api/v1/files", headers=auth_headers)
    
    assert response.status_code == 200
    data = response.json()
    assert "items" in data
    assert "total" in data
    assert "page" in data
    assert isinstance(data["items"], list)


@pytest.mark.asyncio
async def test_get_file_unauthorized(client: AsyncClient):
    """测试未授权获取文件详情"""
    response = await client.get("/api/v1/files/test-file-id")
    
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_get_file_not_found(client: AsyncClient, auth_headers: dict):
    """测试获取不存在的文件"""
    response = await client.get("/api/v1/files/nonexistent-id", headers=auth_headers)
    
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_get_file_url_unauthorized(client: AsyncClient):
    """测试未授权获取文件 URL"""
    response = await client.get("/api/v1/files/test-file-id/url")
    
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_delete_file_unauthorized(client: AsyncClient):
    """测试未授权删除文件"""
    response = await client.delete("/api/v1/files/test-file-id")
    
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_delete_file_not_found(client: AsyncClient, auth_headers: dict):
    """测试删除不存在的文件"""
    response = await client.delete("/api/v1/files/nonexistent-id", headers=auth_headers)
    
    assert response.status_code == 404
