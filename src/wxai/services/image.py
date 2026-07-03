"""图片处理服务 - 缩略图生成、格式转换、压缩"""

from io import BytesIO
from typing import Tuple

from PIL import Image

from wxai.core.logger import get_logger

logger = get_logger(__name__)


class ImageProcessingService:
    """图片处理服务"""

    # 缩略图尺寸配置
    THUMBNAIL_SIZES = {
        "thumbnail": (150, 150),  # 小缩略图
        "medium": (300, 300),     # 中等缩略图
        "large": (800, 800),      # 大缩略图
    }

    # 支持的图片格式
    SUPPORTED_FORMATS = {
        "image/jpeg": "JPEG",
        "image/png": "PNG",
        "image/webp": "WEBP",
        "image/gif": "GIF",
    }

    @staticmethod
    def get_image_dimensions(file_data: BytesIO) -> Tuple[int, int]:
        """获取图片尺寸"""
        file_data.seek(0)
        with Image.open(file_data) as img:
            width, height = img.size
        file_data.seek(0)
        return width, height

    @staticmethod
    def generate_thumbnail(
        file_data: BytesIO,
        size: Tuple[int, int] = (150, 150),
        format: str = "JPEG",
        quality: int = 85,
    ) -> BytesIO:
        """
        生成缩略图
        
        Args:
            file_data: 原始图片数据
            size: 目标尺寸 (width, height)
            format: 输出格式 (JPEG, PNG, WEBP)
            quality: 图片质量 (1-100)
            
        Returns:
            缩略图数据
        """
        file_data.seek(0)
        
        try:
            with Image.open(file_data) as img:
                # 转换为 RGB 模式（如果需要）
                if img.mode in ("RGBA", "P"):
                    img = img.convert("RGB")
                
                # 生成缩略图（保持宽高比）
                img.thumbnail(size, Image.Resampling.LANCZOS)
                
                # 保存到 BytesIO
                output = BytesIO()
                img.save(output, format=format, quality=quality, optimize=True)
                output.seek(0)
                
                return output
                
        except Exception as e:
            logger.error(f"Failed to generate thumbnail: {e}")
            raise

    @staticmethod
    def convert_format(
        file_data: BytesIO,
        target_format: str = "WEBP",
        quality: int = 85,
    ) -> BytesIO:
        """
        转换图片格式
        
        Args:
            file_data: 原始图片数据
            target_format: 目标格式 (JPEG, PNG, WEBP)
            quality: 图片质量 (1-100)
            
        Returns:
            转换后的图片数据
        """
        file_data.seek(0)
        
        try:
            with Image.open(file_data) as img:
                # 转换为 RGB 模式（如果需要）
                if img.mode in ("RGBA", "P") and target_format in ("JPEG", "WEBP"):
                    # 创建白色背景
                    background = Image.new("RGB", img.size, (255, 255, 255))
                    if img.mode == "RGBA":
                        background.paste(img, mask=img.split()[3])  # 使用 alpha 通道作为 mask
                    else:
                        background.paste(img)
                    img = background
                elif img.mode != "RGB":
                    img = img.convert("RGB")
                
                # 保存到 BytesIO
                output = BytesIO()
                img.save(output, format=target_format, quality=quality, optimize=True)
                output.seek(0)
                
                return output
                
        except Exception as e:
            logger.error(f"Failed to convert image format: {e}")
            raise

    @staticmethod
    def compress_image(
        file_data: BytesIO,
        max_size_kb: int = 500,
        quality: int = 85,
    ) -> BytesIO:
        """
        压缩图片
        
        Args:
            file_data: 原始图片数据
            max_size_kb: 最大文件大小（KB）
            quality: 初始质量 (1-100)
            
        Returns:
            压缩后的图片数据
        """
        file_data.seek(0)
        
        try:
            with Image.open(file_data) as img:
                # 转换为 RGB 模式
                if img.mode in ("RGBA", "P"):
                    img = img.convert("RGB")
                
                # 逐步降低质量直到满足大小要求
                current_quality = quality
                output = BytesIO()
                
                while current_quality > 10:
                    output.seek(0)
                    output.truncate()
                    
                    img.save(output, format="JPEG", quality=current_quality, optimize=True)
                    
                    if output.tell() <= max_size_kb * 1024:
                        break
                    
                    current_quality -= 5
                
                output.seek(0)
                return output
                
        except Exception as e:
            logger.error(f"Failed to compress image: {e}")
            raise

    @staticmethod
    def generate_multiple_thumbnails(
        file_data: BytesIO,
        sizes: dict | None = None,
    ) -> dict[str, BytesIO]:
        """
        生成多尺寸缩略图
        
        Args:
            file_data: 原始图片数据
            sizes: 尺寸配置，默认使用 THUMBNAIL_SIZES
            
        Returns:
            缩略图字典 {size_name: thumbnail_data}
        """
        if sizes is None:
            sizes = ImageProcessingService.THUMBNAIL_SIZES
        
        thumbnails = {}
        
        for size_name, size in sizes.items():
            try:
                thumbnail = ImageProcessingService.generate_thumbnail(
                    file_data,
                    size=size,
                    format="JPEG",
                    quality=85,
                )
                thumbnails[size_name] = thumbnail
            except Exception as e:
                logger.error(f"Failed to generate {size_name} thumbnail: {e}")
                continue
        
        return thumbnails

    @staticmethod
    def validate_image(file_data: BytesIO) -> bool:
        """验证是否为有效图片"""
        file_data.seek(0)
        try:
            with Image.open(file_data) as img:
                img.verify()
            file_data.seek(0)
            return True
        except Exception:
            return False


# 全局图片处理服务实例
image_service = ImageProcessingService()
