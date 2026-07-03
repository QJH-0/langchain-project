"""文件模型"""

from datetime import datetime
from typing import TYPE_CHECKING
from uuid import uuid4

from sqlalchemy import BigInteger, Boolean, DateTime, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from wxai.db.session import Base

if TYPE_CHECKING:
    pass


class File(Base):
    """文件模型"""

    __tablename__ = "files"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    filename: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    file_path: Mapped[str] = mapped_column(String(500), nullable=False, index=True)
    file_size: Mapped[int] = mapped_column(BigInteger, nullable=False)
    mime_type: Mapped[str] = mapped_column(String(100), nullable=False)
    file_type: Mapped[str] = mapped_column(String(50), nullable=False, index=True)  # image, document, video, etc.
    file_hash: Mapped[str] = mapped_column(String(64), nullable=False, unique=True, index=True)  # SHA-256
    storage_type: Mapped[str] = mapped_column(String(50), default="minio", nullable=False)  # minio, local, s3
    
    # 图片特有字段
    width: Mapped[int | None] = mapped_column(Integer, nullable=True)
    height: Mapped[int | None] = mapped_column(Integer, nullable=True)
    thumbnail_path: Mapped[str | None] = mapped_column(String(500), nullable=True)
    
    # 元数据
    metadata: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    
    # 上传者信息
    uploaded_by: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    
    # 访问权限
    is_public: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)  # 是否公开
    access_level: Mapped[str] = mapped_column(String(20), default="private", nullable=False)  # private, public, protected
    
    # 访问统计
    download_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    last_accessed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    def is_image(self) -> bool:
        """是否为图片"""
        return self.file_type == "image"

    def is_document(self) -> bool:
        """是否为文档"""
        return self.file_type == "document"

    def get_public_url(self) -> str:
        """获取公开访问 URL（需要结合存储服务实现）"""
        # 这里只是占位符，实际 URL 由存储服务生成
        return f"/files/{self.id}"
