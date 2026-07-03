"""MinIO 对象存储服务"""

import hashlib
from datetime import datetime, timedelta
from io import BytesIO
from typing import BinaryIO
from uuid import uuid4

from minio import Minio
from minio.error import S3Error

from wxai.core.config import settings
from wxai.core.logger import get_logger

logger = get_logger(__name__)


class MinIOStorageService:
    """MinIO 存储服务"""

    def __init__(self):
        """初始化 MinIO 客户端"""
        self.client = Minio(
            endpoint=f"{settings.minio_host}:{settings.minio_port}",
            access_key=settings.minio_access_key,
            secret_key=settings.minio_secret_key,
            secure=settings.minio_use_ssl,
        )
        self.bucket = settings.minio_bucket
        self._ensure_bucket_exists()

    def _ensure_bucket_exists(self) -> None:
        """确保存储桶存在"""
        try:
            if not self.client.bucket_exists(self.bucket):
                self.client.make_bucket(self.bucket)
                logger.info(f"Created MinIO bucket: {self.bucket}")
        except S3Error as e:
            logger.error(f"Failed to ensure bucket exists: {e}")
            raise

    def _generate_object_name(self, filename: str, prefix: str = "uploads") -> str:
        """生成对象名称"""
        ext = filename.split(".")[-1] if "." in filename else ""
        unique_id = str(uuid4())
        timestamp = datetime.now().strftime("%Y%m%d")
        if ext:
            return f"{prefix}/{timestamp}/{unique_id}.{ext}"
        return f"{prefix}/{timestamp}/{unique_id}"

    async def upload_file(
        self,
        file_data: BinaryIO,
        filename: str,
        content_type: str,
        file_size: int,
        metadata: dict | None = None,
    ) -> tuple[str, str]:
        """
        上传文件到 MinIO
        
        Returns:
            (object_name, file_url)
        """
        object_name = self._generate_object_name(filename)
        
        try:
            # 重置文件指针
            file_data.seek(0)
            
            self.client.put_object(
                bucket_name=self.bucket,
                object_name=object_name,
                data=file_data,
                length=file_size,
                content_type=content_type,
                metadata=metadata or {},
            )
            
            # 生成公开访问 URL
            file_url = self._get_public_url(object_name)
            logger.info(f"Uploaded file: {object_name} -> {file_url}")
            
            return object_name, file_url
            
        except S3Error as e:
            logger.error(f"Failed to upload file {filename}: {e}")
            raise

    def _get_public_url(self, object_name: str) -> str:
        """获取公开访问 URL"""
        protocol = "https" if settings.minio_use_ssl else "http"
        return f"{protocol}://{settings.minio_host}:{settings.minio_port}/{self.bucket}/{object_name}"

    def generate_presigned_url(
        self,
        object_name: str,
        expires: timedelta = timedelta(hours=1),
    ) -> str:
        """生成预签名 URL"""
        try:
            url = self.client.presigned_get_object(
                bucket_name=self.bucket,
                object_name=object_name,
                expires=expires,
            )
            return url
        except S3Error as e:
            logger.error(f"Failed to generate presigned URL for {object_name}: {e}")
            raise

    def delete_file(self, object_name: str) -> bool:
        """删除文件"""
        try:
            self.client.remove_object(bucket_name=self.bucket, object_name=object_name)
            logger.info(f"Deleted file: {object_name}")
            return True
        except S3Error as e:
            logger.error(f"Failed to delete file {object_name}: {e}")
            return False

    def get_file(self, object_name: str) -> BytesIO:
        """获取文件内容"""
        try:
            response = self.client.get_object(bucket_name=self.bucket, object_name=object_name)
            return BytesIO(response.read())
        except S3Error as e:
            logger.error(f"Failed to get file {object_name}: {e}")
            raise

    def file_exists(self, object_name: str) -> bool:
        """检查文件是否存在"""
        try:
            self.client.stat_object(bucket_name=self.bucket, object_name=object_name)
            return True
        except S3Error:
            return False

    def get_file_size(self, object_name: str) -> int:
        """获取文件大小"""
        try:
            stat = self.client.stat_object(bucket_name=self.bucket, object_name=object_name)
            return stat.size
        except S3Error as e:
            logger.error(f"Failed to get file size for {object_name}: {e}")
            raise


# 全局存储服务实例
storage_service = MinIOStorageService()


def calculate_file_hash(file_data: BinaryIO) -> str:
    """计算文件 SHA-256 哈希"""
    sha256_hash = hashlib.sha256()
    file_data.seek(0)
    
    # 分块读取以避免内存问题
    for chunk in iter(lambda: file_data.read(8192), b""):
        sha256_hash.update(chunk)
    
    file_data.seek(0)
    return sha256_hash.hexdigest()


def get_file_type(mime_type: str) -> str:
    """根据 MIME 类型获取文件类型分类"""
    mime_type = mime_type.lower()
    
    if mime_type.startswith("image/"):
        return "image"
    elif mime_type.startswith("video/"):
        return "video"
    elif mime_type.startswith("audio/"):
        return "audio"
    elif mime_type in [
        "application/pdf",
        "application/msword",
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "application/vnd.ms-excel",
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        "text/plain",
        "text/markdown",
    ]:
        return "document"
    elif mime_type in [
        "application/zip",
        "application/x-rar-compressed",
        "application/x-7z-compressed",
        "application/x-tar",
        "application/gzip",
    ]:
        return "archive"
    else:
        return "other"
