"""微信图片处理服务"""

from io import BytesIO
from typing import tuple

from PIL import Image
from structlog import get_logger

logger = get_logger(__name__)


class ImageProcessingError(Exception):
    """图片处理错误"""
    pass


class WeChatImageProcessor:
    """微信图片处理器"""

    # 微信支持的图片格式
    SUPPORTED_FORMATS = ["BMP", "PNG", "JPEG", "GIF"]
    
    # 微信图片大小限制（10MB）
    MAX_SIZE = 10 * 1024 * 1024
    
    # 封面图大小限制（2MB）
    MAX_COVER_SIZE = 2 * 1024 * 1024

    @staticmethod
    def process_image(
        image_data: bytes,
        max_size: int = MAX_SIZE,
        target_format: str | None = None
    ) -> tuple[bytes, str]:
        """
        处理图片：格式转换、压缩大小

        Args:
            image_data: 图片二进制数据
            max_size: 最大文件大小（字节）
            target_format: 目标格式（None 表示自动选择）

        Returns:
            (处理后的图片数据, 文件扩展名)

        Raises:
            ImageProcessingError: 图片处理失败
        """
        try:
            image_stream = BytesIO(image_data)
            image_stream.seek(0)
            
            # 打开图片
            img = Image.open(image_stream)
            
            # 验证图片
            try:
                img.verify()
            except Exception as e:
                raise ImageProcessingError(f"Invalid image: {str(e)}")
            
            # 重新打开（verify 后不能再用）
            image_stream.seek(0)
            img = Image.open(image_stream)
            
            original_format = img.format
            if not original_format:
                raise ImageProcessingError("Unknown image format")
            
            # 检查原始大小
            original_size = len(image_data)
            logger.info(
                "Processing image",
                original_format=original_format,
                original_size=original_size,
                max_size=max_size,
            )
            
            # 如果原图符合要求，直接返回
            if (
                original_size <= max_size
                and original_format in WeChatImageProcessor.SUPPORTED_FORMATS
                and target_format is None
            ):
                ext = "jpg" if original_format == "JPEG" else original_format.lower()
                return image_data, ext
            
            # 确定输出格式
            if target_format:
                output_format = target_format.upper()
                ext = target_format.lower()
            else:
                # 自动选择格式
                if img.mode in ("RGBA", "LA") or original_format == "PNG":
                    output_format = "PNG"
                    ext = "png"
                else:
                    output_format = "JPEG"
                    ext = "jpg"
            
            # 转换颜色模式
            if output_format == "JPEG" and img.mode != "RGB":
                img = img.convert("RGB")
            
            # 第一次保存
            output = BytesIO()
            save_kwargs = {"optimize": True}
            
            if output_format == "JPEG":
                save_kwargs["quality"] = 85
            elif output_format == "PNG":
                save_kwargs["compress_level"] = 6
            
            img.save(output, format=output_format, **save_kwargs)
            
            # 检查大小
            output_size = output.tell()
            
            # 如果还是太大，进一步压缩
            if output_size > max_size:
                logger.warning(
                    "Image still too large after compression",
                    output_size=output_size,
                    max_size=max_size,
                )
                
                if output_format == "JPEG":
                    # 降低质量
                    for quality in [75, 65, 55, 45]:
                        output = BytesIO()
                        img.save(output, format="JPEG", optimize=True, quality=quality)
                        if output.tell() <= max_size:
                            break
                    
                    # 如果还是太大，调整尺寸
                    if output.tell() > max_size:
                        output = BytesIO()
                        ratio = (max_size / output.tell()) ** 0.5
                        new_width = int(img.size[0] * ratio)
                        new_height = int(img.size[1] * ratio)
                        
                        if new_width > 0 and new_height > 0:
                            img_resized = img.resize(
                                (new_width, new_height), Image.Resampling.LANCZOS
                            )
                            img_resized.save(output, format="JPEG", optimize=True, quality=75)
                
                elif output_format == "PNG":
                    # PNG 压缩：调整尺寸
                    output_size = output.tell()
                    ratio = (max_size / output_size) ** 0.5
                    new_width = int(img.size[0] * ratio)
                    new_height = int(img.size[1] * ratio)
                    
                    if new_width > 0 and new_height > 0:
                        output = BytesIO()
                        img_resized = img.resize(
                            (new_width, new_height), Image.Resampling.LANCZOS
                        )
                        img_resized.save(output, format="PNG", optimize=True, compress_level=9)
            
            output.seek(0)
            processed_data = output.getvalue()
            
            logger.info(
                "Image processed",
                original_size=original_size,
                processed_size=len(processed_data),
                format=output_format,
            )
            
            return processed_data, ext
            
        except ImageProcessingError:
            raise
        except Exception as e:
            logger.error("Failed to process image", error=str(e))
            raise ImageProcessingError(f"Image processing failed: {str(e)}")

    @staticmethod
    def validate_image(image_data: bytes) -> bool:
        """
        验证图片是否有效

        Args:
            image_data: 图片二进制数据

        Returns:
            是否为有效图片
        """
        try:
            image_stream = BytesIO(image_data)
            image_stream.seek(0)
            img = Image.open(image_stream)
            img.verify()
            return True
        except Exception:
            return False

    @staticmethod
    def get_image_info(image_data: bytes) -> dict[str, any]:
        """
        获取图片信息

        Args:
            image_data: 图片二进制数据

        Returns:
            图片信息字典
        """
        try:
            image_stream = BytesIO(image_data)
            image_stream.seek(0)
            img = Image.open(image_stream)
            
            return {
                "format": img.format,
                "mode": img.mode,
                "size": img.size,
                "width": img.size[0],
                "height": img.size[1],
                "size_bytes": len(image_data),
            }
        except Exception as e:
            logger.error("Failed to get image info", error=str(e))
            return {}
