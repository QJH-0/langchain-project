"""文件服务层 - 文件去重、类型校验、大小限制"""

from datetime import datetime, timedelta
from io import BytesIO
from typing import BinaryIO
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from wxai.core.config import settings
from wxai.core.logger import get_logger
from wxai.models.file import File
from wxai.services.image import image_service
from wxai.services.storage import (
    calculate_file_hash,
    get_file_type,
    storage_service,
)

logger = get_logger(__name__)


# 文件大小限制（从配置读取）
MAX_FILE_SIZES = {
    "image": lambda: settings.max_file_size_image,
    "document": lambda: settings.max_file_size_document,
    "video": lambda: settings.max_file_size_video,
    "other": lambda: settings.max_file_size_other,
}


class FileService:
    """文件服务"""

    def __init__(self):
        """初始化文件服务"""
        self.storage = storage_service
        self.image_processor = image_service

    def validate_file_type(self, mime_type: str) -> bool:
        """验证文件类型是否允许"""
        return mime_type.lower() in settings.allowed_mime_types

    def validate_file_size(self, file_size: int, file_type: str) -> bool:
        """验证文件大小是否在限制范围内"""
        max_size_func = MAX_FILE_SIZES.get(file_type, MAX_FILE_SIZES["other"])
        max_size = max_size_func() if callable(max_size_func) else max_size_func
        return file_size <= max_size

    async def check_file_duplicate(
        self,
        session: AsyncSession,
        file_hash: str,
    ) -> File | None:
        """检查文件是否已存在（基于哈希）"""
        result = await session.execute(
            select(File).where(File.file_hash == file_hash, File.is_deleted == False)
        )
        return result.scalar_one_or_none()

    async def upload_file(
        self,
        session: AsyncSession,
        file_data: BinaryIO,
        filename: str,
        content_type: str,
        uploaded_by: str | None = None,
    ) -> File:
        """
        上传文件
        
        Args:
            session: 数据库会话
            file_data: 文件数据
            filename: 文件名
            content_type: MIME 类型
            uploaded_by: 上传者 ID
            
        Returns:
            文件记录
        """
        # 计算文件大小
        file_data.seek(0, 2)  # 移动到文件末尾
        file_size = file_data.tell()
        file_data.seek(0)  # 重置到开头

        # 验证文件类型
        if not self.validate_file_type(content_type):
            raise ValueError(f"File type {content_type} is not allowed")

        # 获取文件类型分类
        file_type = get_file_type(content_type)

        # 验证文件大小
        if not self.validate_file_size(file_size, file_type):
            max_size_func = MAX_FILE_SIZES.get(file_type, MAX_FILE_SIZES["other"])
            max_size = max_size_func() if callable(max_size_func) else max_size_func
            raise ValueError(f"File size exceeds maximum allowed size of {max_size / 1024 / 1024:.1f}MB")

        # 计算文件哈希
        file_hash = calculate_file_hash(file_data)

        # 检查文件是否已存在
        existing_file = await self.check_file_duplicate(session, file_hash)
        if existing_file:
            logger.info(f"File already exists: {file_hash}")
            return existing_file

        # 上传到 MinIO
        object_name, file_url = await self.storage.upload_file(
            file_data=file_data,
            filename=filename,
            content_type=content_type,
            file_size=file_size,
        )

        # 图片处理
        width = None
        height = None
        thumbnail_path = None

        if file_type == "image":
            try:
                file_data.seek(0)
                width, height = self.image_processor.get_image_dimensions(file_data)

                # 生成缩略图
                file_data.seek(0)
                thumbnail = self.image_processor.generate_thumbnail(
                    file_data,
                    size=(150, 150),
                    format="JPEG",
                    quality=85,
                )

                # 上传缩略图
                thumbnail_object_name, thumbnail_url = await self.storage.upload_file(
                    file_data=thumbnail,
                    filename=f"thumb_{filename}",
                    content_type="image/jpeg",
                    file_size=thumbnail.tell(),
                )
                thumbnail_path = thumbnail_object_name

            except Exception as e:
                logger.error(f"Failed to process image: {e}")

        # 创建文件记录
        file_record = File(
            filename=object_name,
            original_filename=filename,
            file_path=object_name,
            file_size=file_size,
            mime_type=content_type,
            file_type=file_type,
            file_hash=file_hash,
            storage_type="minio",
            width=width,
            height=height,
            thumbnail_path=thumbnail_path,
            uploaded_by=uploaded_by,
        )

        session.add(file_record)
        await session.flush()
        await session.refresh(file_record)

        logger.info(f"File uploaded successfully: {file_record.id}")
        return file_record

    async def delete_file(
        self,
        session: AsyncSession,
        file_id: str,
        deleted_by: str | None = None,
    ) -> bool:
        """
        删除文件
        
        Args:
            session: 数据库会话
            file_id: 文件 ID
            deleted_by: 删除者 ID
            
        Returns:
            是否删除成功
        """
        result = await session.execute(
            select(File).where(File.id == file_id, File.is_deleted == False)
        )
        file_record = result.scalar_one_or_none()

        if not file_record:
            return False

        # 软删除数据库记录
        file_record.soft_delete(deleted_by=deleted_by)

        # 删除 MinIO 中的文件
        if file_record.file_path:
            self.storage.delete_file(file_record.file_path)

        # 删除缩略图
        if file_record.thumbnail_path:
            self.storage.delete_file(file_record.thumbnail_path)

        logger.info(f"File deleted: {file_id}")
        return True

    async def get_file(
        self,
        session: AsyncSession,
        file_id: str,
    ) -> File | None:
        """获取文件记录"""
        result = await session.execute(
            select(File).where(File.id == file_id, File.is_deleted == False)
        )
        return result.scalar_one_or_none()

    async def get_file_url(
        self,
        session: AsyncSession,
        file_id: str,
        expires: timedelta = timedelta(hours=1),
    ) -> str | None:
        """
        获取文件预签名 URL
        
        Args:
            session: 数据库会话
            file_id: 文件 ID
            expires: 过期时间
            
        Returns:
            预签名 URL
        """
        file_record = await self.get_file(session, file_id)
        if not file_record:
            return None

        # 更新访问统计
        file_record.download_count += 1
        file_record.last_accessed_at = datetime.utcnow()

        # 生成预签名 URL
        return self.storage.generate_presigned_url(file_record.file_path, expires)

    async def list_files(
        self,
        session: AsyncSession,
        file_type: str | None = None,
        uploaded_by: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[File], int]:
        """
        列出文件
        
        Args:
            session: 数据库会话
            file_type: 文件类型筛选
            uploaded_by: 上传者筛选
            page: 页码
            page_size: 每页数量
            
        Returns:
            (文件列表, 总数)
        """
        query = select(File).where(File.is_deleted == False)

        if file_type:
            query = query.where(File.file_type == file_type)

        if uploaded_by:
            query = query.where(File.uploaded_by == uploaded_by)

        # 获取总数
        count_query = select(File.__table__.count()).where(File.is_deleted == False)
        if file_type:
            count_query = count_query.where(File.file_type == file_type)
        if uploaded_by:
            count_query = count_query.where(File.uploaded_by == uploaded_by)

        total_result = await session.execute(count_query)
        total = total_result.scalar()

        # 分页查询
        query = query.order_by(File.created_at.desc())
        query = query.offset((page - 1) * page_size).limit(page_size)

        result = await session.execute(query)
        files = result.scalars().all()

        return list(files), total


# 全局文件服务实例
file_service = FileService()
