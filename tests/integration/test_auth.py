"""认证集成测试"""

import pytest
from httpx import AsyncClient

from wxai.core.app import create_app


@pytest.fixture
async def client():
    """创建测试客户端"""
    app = create_app()
    async with AsyncClient(app=app, base_url="http://test") as ac:
        yield ac


@pytest.mark.asyncio
async def test_register_user(client: AsyncClient):
    """测试用户注册"""
    user_data = {
        "username": "testuser",
        "email": "test@example.com",
        "full_name": "Test User",
        "password": "TestPassword123!",
    }
    response = await client.post("/api/v1/auth/register", json=user_data)
    assert response.status_code == 200
    data = response.json()
    assert data["username"] == "testuser"
    assert data["email"] == "test@example.com"
    assert data["full_name"] == "Test User"


@pytest.mark.asyncio
async def test_register_duplicate_username(client: AsyncClient):
    """测试重复用户名注册"""
    user_data = {
        "username": "testuser",
        "email": "test2@example.com",
        "full_name": "Test User 2",
        "password": "TestPassword123!",
    }
    response = await client.post("/api/v1/auth/register", json=user_data)
    assert response.status_code == 400


@pytest.mark.asyncio
async def test_register_weak_password(client: AsyncClient):
    """测试弱密码注册"""
    user_data = {
        "username": "testuser2",
        "email": "test3@example.com",
        "full_name": "Test User 3",
        "password": "weak",
    }
    response = await client.post("/api/v1/auth/register", json=user_data)
    assert response.status_code == 400


@pytest.mark.asyncio
async def test_login(client: AsyncClient):
    """测试用户登录"""
    # 先注册用户
    user_data = {
        "username": "logintest",
        "email": "login@example.com",
        "full_name": "Login Test",
        "password": "LoginPassword123!",
    }
    await client.post("/api/v1/auth/register", json=user_data)

    # 登录
    login_data = {"username": "logintest", "password": "LoginPassword123!"}
    response = await client.post("/api/v1/auth/login", json=login_data)
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert "refresh_token" in data
    assert data["token_type"] == "bearer"


@pytest.mark.asyncio
async def test_login_wrong_password(client: AsyncClient):
    """测试错误密码登录"""
    login_data = {"username": "logintest", "password": "WrongPassword123!"}
    response = await client.post("/api/v1/auth/login", json=login_data)
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_get_current_user(client: AsyncClient):
    """测试获取当前用户"""
    # 先注册并登录
    user_data = {
        "username": "currentuser",
        "email": "current@example.com",
        "full_name": "Current User",
        "password": "CurrentPassword123!",
    }
    await client.post("/api/v1/auth/register", json=user_data)

    login_data = {"username": "currentuser", "password": "CurrentPassword123!"}
    login_response = await client.post("/api/v1/auth/login", json=login_data)
    token = login_response.json()["access_token"]

    # 获取当前用户
    headers = {"Authorization": f"Bearer {token}"}
    response = await client.get("/api/v1/auth/me", headers=headers)
    assert response.status_code == 200
    data = response.json()
    assert data["username"] == "currentuser"
    assert data["email"] == "current@example.com"


@pytest.mark.asyncio
async def test_get_current_user_without_token(client: AsyncClient):
    """测试无令牌获取当前用户"""
    response = await client.get("/api/v1/auth/me")
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_refresh_token(client: AsyncClient):
    """测试刷新令牌"""
    # 先注册并登录
    user_data = {
        "username": "refreshtest",
        "email": "refresh@example.com",
        "full_name": "Refresh Test",
        "password": "RefreshPassword123!",
    }
    await client.post("/api/v1/auth/register", json=user_data)

    login_data = {"username": "refreshtest", "password": "RefreshPassword123!"}
    login_response = await client.post("/api/v1/auth/login", json=login_data)
    refresh_token = login_response.json()["refresh_token"]

    # 刷新令牌
    refresh_data = {"refresh_token": refresh_token}
    response = await client.post("/api/v1/auth/refresh", json=refresh_data)
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert "refresh_token" in data


@pytest.mark.asyncio
async def test_logout(client: AsyncClient):
    """测试登出"""
    # 先注册并登录
    user_data = {
        "username": "logouttest",
        "email": "logout@example.com",
        "full_name": "Logout Test",
        "password": "LogoutPassword123!",
    }
    await client.post("/api/v1/auth/register", json=user_data)

    login_data = {"username": "logouttest", "password": "LogoutPassword123!"}
    login_response = await client.post("/api/v1/auth/login", json=login_data)
    token = login_response.json()["access_token"]

    # 登出
    headers = {"Authorization": f"Bearer {token}"}
    response = await client.post("/api/v1/auth/logout", headers=headers)
    assert response.status_code == 200
