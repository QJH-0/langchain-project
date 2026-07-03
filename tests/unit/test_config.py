"""配置管理单元测试"""

import pytest
from pydantic import ValidationError

from wxai.core.config import Settings


def test_default_settings():
    """测试默认配置"""
    settings = Settings()
    assert settings.app_name == "wxai"
    assert settings.app_env == "development"
    assert settings.app_debug is True
    assert settings.app_version == "0.1.0"


def test_cors_origins_parsing():
    """测试 CORS 源解析"""
    settings = Settings(cors_origins="http://localhost:3000,http://localhost:8080")
    assert settings.cors_origins == ["http://localhost:3000", "http://localhost:8080"]


def test_environment_detection():
    """测试环境检测"""
    dev_settings = Settings(app_env="development")
    assert dev_settings.is_development is True
    assert dev_settings.is_production is False
    assert dev_settings.is_testing is False

    prod_settings = Settings(app_env="production")
    assert prod_settings.is_development is False
    assert prod_settings.is_production is True
    assert prod_settings.is_testing is False

    test_settings = Settings(app_env="testing")
    assert test_settings.is_development is False
    assert test_settings.is_production is False
    assert test_settings.is_testing is True


def test_database_url():
    """测试数据库 URL"""
    settings = Settings(
        postgres_host="localhost",
        postgres_port=5432,
        postgres_user="test",
        postgres_password="test",
        postgres_db="test_db",
    )
    assert "postgresql+asyncpg://" in settings.database_url
    assert "test:test@localhost:5432/test_db" in settings.database_url
