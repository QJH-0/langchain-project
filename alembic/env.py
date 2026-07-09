"""Alembic 环境配置"""

from logging.config import fileConfig
from sqlalchemy import engine_from_config, pool
from alembic import context
import sys
import os
from urllib.parse import quote

# 添加项目根目录到 Python 路径
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from wxai.core.config import settings
from wxai.db.session import Base
from wxai.models import *  # 导入所有模型

# this is the Alembic Config object
config = context.config

# 设置数据库 URL（Alembic 使用同步引擎，需要转换 asyncpg → psycopg）
# 从各个参数构建 URL 以避免 ConfigParser 插值问题
if settings.DATABASE_TYPE == "postgres":
    # 对密码进行 URL 编码以处理特殊字符
    encoded_password = quote(settings.POSTGRES_PASSWORD.get_secret_value(), safe='')
    sync_db_url = f"postgresql://{settings.POSTGRES_USER}:{encoded_password}@{settings.POSTGRES_HOST}:{settings.POSTGRES_PORT}/{settings.POSTGRES_DB}"
elif settings.DATABASE_TYPE == "sqlite":
    sync_db_url = f"sqlite:///{settings.SQLITE_DB_PATH}"
else:
    sync_db_url = settings.DATABASE_URL
    if "+asyncpg" in sync_db_url:
        sync_db_url = sync_db_url.replace("+asyncpg", "+psycopg")
    elif "+aiosqlite" in sync_db_url:
        sync_db_url = sync_db_url.replace("+aiosqlite", "")

# 将 URL 存储为全局变量供后续使用
DB_URL = sync_db_url

# Interpret the config file for Python logging.
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# add your model's MetaData object here
target_metadata = Base.metadata

def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode."""
    context.configure(
        url=DB_URL,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Run migrations in 'online' mode."""
    connectable = engine_from_config(
        {"sqlalchemy.url": DB_URL},
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata
        )

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
