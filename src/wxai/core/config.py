"""配置管理系统 - 基于 Pydantic Settings v2"""

from typing import List
from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """应用配置 - 支持环境变量和 .env 文件"""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Application
    app_name: str = Field(default="wxai", description="应用名称")
    app_env: str = Field(default="development", description="运行环境")
    app_debug: bool = Field(default=True, description="调试模式")
    app_version: str = Field(default="0.1.0", description="应用版本")

    # Server
    host: str = Field(default="0.0.0.0", description="服务监听地址")
    port: int = Field(default=8000, description="服务端口")
    workers: int = Field(default=1, description="工作进程数")

    # Database
    postgres_host: str = Field(default="postgres", description="PostgreSQL 主机")
    postgres_port: int = Field(default=5432, description="PostgreSQL 端口")
    postgres_user: str = Field(default="wxai", description="PostgreSQL 用户")
    postgres_password: str = Field(default="wxai_password", description="PostgreSQL 密码")
    postgres_db: str = Field(default="wxai", description="PostgreSQL 数据库名")
    database_url: str = Field(
        default="postgresql+asyncpg://wxai:wxai_password@postgres:5432/wxai",
        description="数据库连接 URL",
    )

    # Redis
    redis_host: str = Field(default="redis", description="Redis 主机")
    redis_port: int = Field(default=6379, description="Redis 端口")
    redis_db: int = Field(default=0, description="Redis 数据库")
    redis_password: str = Field(default="", description="Redis 密码")
    redis_url: str = Field(
        default="redis://redis:6379/0",
        description="Redis 连接 URL",
    )

    # Elasticsearch
    es_host: str = Field(default="elasticsearch", description="Elasticsearch 主机")
    es_port: int = Field(default=9200, description="Elasticsearch 端口")
    es_transport_port: int = Field(default=9300, description="Elasticsearch 传输端口")
    es_url: str = Field(
        default="http://elasticsearch:9200",
        description="Elasticsearch URL",
    )

    # MinIO
    minio_host: str = Field(default="minio", description="MinIO 主机")
    minio_port: int = Field(default=9000, description="MinIO 端口")
    minio_console_port: int = Field(default=9001, description="MinIO 控制台端口")
    minio_root_user: str = Field(default="minioadmin", description="MinIO 根用户")
    minio_root_password: str = Field(default="minioadmin", description="MinIO 根密码")
    minio_access_key: str = Field(default="minioadmin", description="MinIO 访问密钥")
    minio_secret_key: str = Field(default="minioadmin", description="MinIO 秘密密钥")
    minio_bucket: str = Field(default="wxai", description="MinIO 存储桶")
    minio_use_ssl: bool = Field(default=False, description="MinIO 是否使用 SSL")

    # Celery
    celery_broker_url: str = Field(
        default="redis://redis:6379/0",
        description="Celery Broker URL",
    )
    celery_result_backend: str = Field(
        default="redis://redis:6379/0",
        description="Celery Result Backend",
    )
    flower_port: int = Field(default=5555, description="Flower 监控端口")

    # Security
    secret_key: str = Field(
        default="your-secret-key-change-in-production",
        description="应用密钥",
    )
    jwt_secret_key: str = Field(
        default="your-jwt-secret-key-change-in-production",
        description="JWT 密钥",
    )
    jwt_algorithm: str = Field(default="HS256", description="JWT 算法")
    access_token_expire_minutes: int = Field(default=15, description="访问令牌过期时间（分钟）")
    refresh_token_expire_days: int = Field(default=7, description="刷新令牌过期时间（天）")

    # CORS
    cors_origins: List[str] = Field(
        default=["http://localhost:3000", "http://localhost:8080"],
        description="CORS 允许的源",
    )
    cors_allow_credentials: bool = Field(default=True, description="CORS 允许凭证")
    cors_allow_methods: List[str] = Field(default=["*"], description="CORS 允许的方法")
    cors_allow_headers: List[str] = Field(default=["*"], description="CORS 允许的头部")

    # Logging
    log_level: str = Field(default="INFO", description="日志级别")
    log_format: str = Field(default="json", description="日志格式")

    # Monitoring
    metrics_enabled: bool = Field(default=True, description="启用指标")
    metrics_path: str = Field(default="/metrics", description="指标路径")
    tracing_enabled: bool = Field(default=False, description="启用追踪")

    # AI
    openai_api_key: str = Field(default="", description="OpenAI API 密钥")
    openai_base_url: str = Field(
        default="https://api.openai.com/v1",
        description="OpenAI Base URL",
    )
    openai_model: str = Field(default="gpt-4o", description="OpenAI 模型")
    anthropic_api_key: str = Field(default="", description="Anthropic API 密钥")
    anthropic_model: str = Field(
        default="claude-3-opus-20240229",
        description="Anthropic 模型",
    )
    
    # AI 模型路由配置
    ai_circuit_breaker_threshold: int = Field(default=5, description="熔断器失败阈值")
    ai_circuit_breaker_timeout: int = Field(default=60, description="熔断器超时时间（秒）")
    ai_health_check_interval: int = Field(default=300, description="健康检查间隔（秒）")
    ai_default_temperature: float = Field(default=0.7, description="默认温度")
    ai_default_max_tokens: int = Field(default=4096, description="默认最大 Token 数")
    
    # 内容审核配置
    moderation_enabled: bool = Field(default=True, description="是否启用内容审核")
    moderation_threshold: float = Field(default=0.8, description="审核阈值")
    moderation_warning_threshold: float = Field(default=0.5, description="审核警告阈值")

    # File Upload
    max_file_size_image: int = Field(default=10 * 1024 * 1024, description="图片最大文件大小（字节）")
    max_file_size_document: int = Field(default=50 * 1024 * 1024, description="文档最大文件大小（字节）")
    max_file_size_video: int = Field(default=100 * 1024 * 1024, description="视频最大文件大小（字节）")
    max_file_size_other: int = Field(default=20 * 1024 * 1024, description="其他文件最大文件大小（字节）")
    allowed_mime_types: List[str] = Field(
        default=[
            "image/jpeg",
            "image/png",
            "image/webp",
            "image/gif",
            "image/svg+xml",
            "application/pdf",
            "application/msword",
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            "application/vnd.ms-excel",
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            "application/vnd.ms-powerpoint",
            "application/vnd.openxmlformats-officedocument.presentationml.presentation",
            "text/plain",
            "text/markdown",
            "text/csv",
            "text/x-python",
            "text/javascript",
            "application/json",
            "application/xml",
            "text/xml",
        ],
        description="允许的 MIME 类型",
    )
    file_presigned_url_expires: int = Field(default=3600, description="预签名 URL 过期时间（秒）")

    # News Crawler
    crawler_user_agents: List[str] = Field(
        default=[
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        ],
        description="爬虫 User-Agent 列表",
    )
    crawler_request_delay_min: float = Field(default=1.0, description="请求最小延迟（秒）")
    crawler_request_delay_max: float = Field(default=5.0, description="请求最大延迟（秒）")
    crawler_timeout: int = Field(default=30, description="请求超时时间（秒）")
    crawler_max_retries: int = Field(default=3, description="最大重试次数")
    crawler_proxy_enabled: bool = Field(default=False, description="是否启用代理")
    crawler_proxy_list: List[str] = Field(default=[], description="代理列表")
    crawler_stealth_mode: bool = Field(default=True, description="是否启用隐身模式")
    crawler_headless: bool = Field(default=True, description="是否使用无头浏览器")
    crawler_simhash_threshold: int = Field(default=3, description="SimHash 去重阈值")
    crawler_minhash_threshold: float = Field(default=0.85, description="MinHash 去重阈值")

    @field_validator("cors_origins", mode="before")
    @classmethod
    def parse_cors_origins(cls, v):
        """解析 CORS 源配置"""
        if isinstance(v, str):
            return [origin.strip() for origin in v.split(",")]
        return v

    @property
    def is_development(self) -> bool:
        """是否为开发环境"""
        return self.app_env == "development"

    @property
    def is_production(self) -> bool:
        """是否为生产环境"""
        return self.app_env == "production"

    @property
    def is_testing(self) -> bool:
        """是否为测试环境"""
        return self.app_env == "testing"


# 全局配置实例
settings = Settings()
