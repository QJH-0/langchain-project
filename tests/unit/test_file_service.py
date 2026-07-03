"""文件服务单元测试"""

import pytest
from io import BytesIO
from unittest.mock import Mock, AsyncMock, patch


@pytest.fixture
def mock_storage_service():
    """模拟存储服务"""
    storage = Mock()
    storage.upload_file = AsyncMock(return_value=("object_name", "http://example.com/file"))
    storage.delete_file = Mock(return_value=True)
    storage.generate_presigned_url = Mock(return_value="http://example.com/presigned")
    return storage


@pytest.fixture
def mock_image_service():
    """模拟图片处理服务"""
    image = Mock()
    image.get_image_dimensions = Mock(return_value=(800, 600))
    image.generate_thumbnail = Mock(return_value=BytesIO(b"thumbnail_data"))
    return image


def test_calculate_file_hash():
    """测试文件哈希计算"""
    from wxai.services.storage import calculate_file_hash
    
    file_data = BytesIO(b"test content")
    file_hash = calculate_file_hash(file_data)
    
    assert file_hash is not None
    assert len(file_hash) == 64  # SHA-256 长度
    assert isinstance(file_hash, str)


def test_get_file_type():
    """测试文件类型分类"""
    from wxai.services.storage import get_file_type
    
    # 图片
    assert get_file_type("image/jpeg") == "image"
    assert get_file_type("image/png") == "image"
    
    # 文档
    assert get_file_type("application/pdf") == "document"
    assert get_file_type("text/plain") == "document"
    
    # 视频
    assert get_file_type("video/mp4") == "video"
    
    # 其他
    assert get_file_type("application/zip") == "archive"
    assert get_file_type("unknown/type") == "other"


def test_file_service_validate_file_type():
    """测试文件类型验证"""
    from wxai.services.file import FileService
    from wxai.core.config import settings
    
    service = FileService()
    
    # 允许的类型
    assert service.validate_file_type("image/jpeg") is True
    assert service.validate_file_type("application/pdf") is True
    
    # 不允许的类型
    assert service.validate_file_type("application/exe") is False


def test_file_service_validate_file_size():
    """测试文件大小验证"""
    from wxai.services.file import FileService
    
    service = FileService()
    
    # 图片大小验证
    assert service.validate_file_size(5 * 1024 * 1024, "image") is True  # 5MB
    assert service.validate_file_size(15 * 1024 * 1024, "image") is False  # 15MB 超过限制
    
    # 文档大小验证
    assert service.validate_file_size(30 * 1024 * 1024, "document") is True  # 30MB
    assert service.validate_file_size(60 * 1024 * 1024, "document") is False  # 60MB 超过限制


def test_image_processing_service_get_dimensions():
    """测试获取图片尺寸"""
    from wxai.services.image import ImageProcessingService
    from PIL import Image
    
    # 创建测试图片
    img = Image.new("RGB", (800, 600), color="red")
    file_data = BytesIO()
    img.save(file_data, format="JPEG")
    file_data.seek(0)
    
    width, height = ImageProcessingService.get_image_dimensions(file_data)
    
    assert width == 800
    assert height == 600


def test_image_processing_service_generate_thumbnail():
    """测试生成缩略图"""
    from wxai.services.image import ImageProcessingService
    from PIL import Image
    
    # 创建测试图片
    img = Image.new("RGB", (800, 600), color="red")
    file_data = BytesIO()
    img.save(file_data, format="JPEG")
    file_data.seek(0)
    
    thumbnail = ImageProcessingService.generate_thumbnail(
        file_data,
        size=(150, 150),
        format="JPEG",
        quality=85,
    )
    
    assert thumbnail is not None
    assert isinstance(thumbnail, BytesIO)
    
    # 验证缩略图尺寸
    thumbnail.seek(0)
    thumb_img = Image.open(thumbnail)
    assert thumb_img.size[0] <= 150
    assert thumb_img.size[1] <= 150


def test_image_processing_service_validate_image():
    """测试图片验证"""
    from wxai.services.image import ImageProcessingService
    from PIL import Image
    
    # 有效图片
    img = Image.new("RGB", (800, 600), color="red")
    file_data = BytesIO()
    img.save(file_data, format="JPEG")
    file_data.seek(0)
    
    assert ImageProcessingService.validate_image(file_data) is True
    
    # 无效数据
    invalid_data = BytesIO(b"not an image")
    assert ImageProcessingService.validate_image(invalid_data) is False
