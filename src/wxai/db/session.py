"""数据库会话管理"""

from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import declarative_base, sessionmaker

from wxai.core.config import settings, DatabaseType


def _build_database_url() -> str:
    """根据配置构建数据库 URL"""
    if settings.DATABASE_TYPE == DatabaseType.SQLITE:
        return f"sqlite+aiosqlite:///{settings.SQLITE_DB_PATH}"
    # PostgreSQL: 使用配置的 DATABASE_URL
    return settings.DATABASE_URL


DATABASE_URL = _build_database_url()

engine = create_async_engine(
    DATABASE_URL,
    future=True,
    # SQLite 不需要 pool_pre_ping，且在异步模式下会导致 MissingGreenlet 错误
    pool_pre_ping=settings.DATABASE_TYPE != DatabaseType.SQLITE,
    pool_recycle=3600,
    echo=settings.DEBUG
)
async_session = sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)

Base = declarative_base()
