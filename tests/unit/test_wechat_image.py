"""微信图片处理服务单元测试"""

import pytest
from PIL import Image
from io import BytesIO

from wxai.services.wechat_image import WeChatImageProcessor, ImageProcessingError


@pytest.fixture
def sample_image():
    """创建测试图片"""
    img = Image.new('RGB', (100, 100), color='red')
    buffer = BytesIO()
    img.save(buffer, format='JPEG')
    buffer.seek(0)
    return buffer.getvalue()


@pytest.fixture
def large_image():
    """创建大尺寸测试图片"""
    img = Image.new('RGB', (2000, 2000), color='blue')
    buffer = BytesIO()
    img.save(buffer, format='JPEG', quality=95)
    buffer.seek(0)
    return buffer.getvalue()


class TestWeChatImageProcessor:
    """测试微信图片处理器"""

    def test_validate_image_success(self, sample_image):
        """测试图片验证成功"""
        assert WeChatImageProcessor.validate_image(sample_image) is True

    def test_validate_image_failure(self):
        """测试图片验证失败"""
        assert WeChatImageProcessor.validate_image(b"invalid image data") is False

    def test_get_image_info(self, sample_image):
        """测试获取图片信息"""
        info = WeChatImageProcessor.get_image_info(sample_image)
        assert info["format"] == "JPEG"
        assert info["mode"] == "RGB"
        assert info["width"] == 100
        assert info["height"] == 100
        assert info["size_bytes"] > 0

    def test_process_image_no_compression_needed(self, sample_image):
        """测试不需要压缩的图片"""
        processed, ext = WeChatImageProcessor.process_image(sample_image, max_size=10 * 1024 * 1024)
        assert ext == "jpg"
        assert len(processed) > 0

    def test_process_image_with_compression(self, large_image):
        """测试需要压缩的图片"""
        processed, ext = WeChatImageProcessor.process_image(large_image, max_size=100 * 1024)
        assert ext == "jpg"
        assert len(processed) <= 100 * 1024 or len(processed) < len(large_image)

    def test_process_image_png_format(self):
        """测试 PNG 格式转换"""
        img = Image.new('RGBA', (100, 100), color=(255, 0, 0, 128))
        buffer = BytesIO()
        img.save(buffer, format='PNG')
        buffer.seek(0)
        
        processed, ext = WeChatImageProcessor.process_image(buffer.getvalue())
        assert ext == "png"
        assert len(processed) > 0

    def test_process_image_invalid_data(self):
        """测试无效图片数据"""
        with pytest.raises(ImageProcessingError):
            WeChatImageProcessor.process_image(b"invalid data")
