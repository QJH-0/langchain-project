"""应用配置管理"""

from enum import StrEnum
from typing import Optional
import redis.asyncio as redis

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict
from dotenv import find_dotenv


class DatabaseType(StrEnum):
    """数据库类型"""
    SQLITE = "sqlite"
    POSTGRES = "postgres"


class Settings(BaseSettings):
    """应用配置"""
    
    model_config = SettingsConfigDict(
        env_file=find_dotenv(),
        env_file_encoding="utf-8",
        env_ignore_empty=True,
        extra="ignore",
    )
    
    # 应用配置
    APP_NAME: str = "WXAI 智能内容平台"
    APP_VERSION: str = "0.8.0"
    DEBUG: bool = False
    ENVIRONMENT: str = "development"
    
    # 服务器配置
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    
    # 数据库配置
    DATABASE_TYPE: DatabaseType = DatabaseType.POSTGRES
    DATABASE_URL: str = Field(
        default="postgresql+asyncpg://user:password@localhost:5432/wxai",
        description="数据库连接 URL"
    )
    
    # PostgreSQL 配置（当 DATABASE_TYPE=postgres 时使用）
    POSTGRES_USER: Optional[str] = None
    POSTGRES_PASSWORD: Optional[SecretStr] = None
    POSTGRES_HOST: Optional[str] = None
    POSTGRES_PORT: Optional[int] = None
    POSTGRES_DB: Optional[str] = None
    
    # SQLite 配置（当 DATABASE_TYPE=sqlite 时间使用）
    SQLITE_DB_PATH: str = "wxai.db"
    
    # Redis 配置
    REDIS_URL: str = "redis://localhost:6379/0"
    
    # Elasticsearch 配置
    ELASTICSEARCH_URL: str = "http://localhost:9200"
    
    # 搜索配置
    EMBEDDING_MODEL: str = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
    SEARCH_DEFAULT_PAGE_SIZE: int = 10
    SEARCH_MAX_PAGE_SIZE: int = 100
    VECTOR_SEARCH_K: int = 20
    VECTOR_MIN_SCORE: float = 0.7
    RRF_K: int = 60
    VECTOR_DIMENSIONS: int = 384  # paraphrase-multilingual-MiniLM-L12-v2 的维度
    
    # MinIO 配置
    MINIO_ENDPOINT: str = "localhost:9000"
    MINIO_ACCESS_KEY: str = "minioadmin"
    MINIO_SECRET_KEY: str = "minioadmin"
    MINIO_BUCKET: str = "wxai"
    MINIO_SECURE: bool = False
    
    # AI 配置
    OPENAI_API_KEY: Optional[SecretStr] = None
    ANTHROPIC_API_KEY: Optional[SecretStr] = None
    DEFAULT_MODEL: Optional[str] = None
    
    # Ollama 云端配置
    OLLAMA_BASE_URL: Optional[str] = None
    OLLAMA_API_KEY: Optional[SecretStr] = None
    OLLAMA_MODEL: Optional[str] = None
    
    # JWT 配置
    SECRET_KEY: str = Field(..., description="JWT 密钥，生产环境必须设置强密钥")
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    
    # 工作流配置
    WORKFLOW_CHECKPOINT_DB: str = "workflow_checkpoints.db"
    
    # OpenTelemetry 配置
    JAEGER_AGENT_HOST: Optional[str] = None
    JAEGER_AGENT_PORT: int = 6831
    
    # Sentry 配置（错误追踪）
    SENTRY_DSN: Optional[str] = None
    SENTRY_ENVIRONMENT: str = "development"
    SENTRY_SAMPLE_RATE: float = 1.0


# 全局 Redis 连接池
_redis_pool: Optional[redis.ConnectionPool] = None


async def get_redis_pool() -> redis.ConnectionPool:
    """获取 Redis 连接池"""
    global _redis_pool
    if _redis_pool is None:
        _redis_pool = redis.ConnectionPool.from_url(settings.REDIS_URL)
    return _redis_pool


async def get_redis_client() -> redis.Redis:
    """获取 Redis 客户端"""
    pool = await get_redis_pool()
    return redis.Redis(connection_pool=pool)


async def close_redis_pool():
    """关闭 Redis 连接池"""
    global _redis_pool
    if _redis_pool:
        await _redis_pool.aclose()
        _redis_pool = None


settings = Settings()
