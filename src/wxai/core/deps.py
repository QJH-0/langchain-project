"""数据库依赖"""

from typing import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncSession

from wxai.db.session import async_session


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """获取数据库会话依赖"""
    async with async_session() as session:
        try:
            yield session
        finally:
            await session.close()
