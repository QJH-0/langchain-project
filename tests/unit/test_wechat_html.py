"""微信 HTML 转换服务单元测试"""

import pytest

from wxai.services.wechat_html import WeChatHTMLConverter


class TestWeChatHTMLConverter:
    """测试微信 HTML 转换器"""

    def test_markdown_to_html_basic(self):
        """测试基本的 Markdown 转 HTML"""
        converter = WeChatHTMLConverter()
        markdown = "# 标题\n\n这是一段文字。"
        html = converter.markdown_to_html(markdown)
        assert "标题" in html
        assert "这是一段文字" in html

    def test_markdown_to_html_with_code(self):
        """测试包含代码块的 Markdown"""
        converter = WeChatHTMLConverter()
        markdown = "```python\ndef hello():\n    print('world')\n```"
        html = converter.markdown_to_html(markdown)
        assert "hello" in html
        assert "print" in html

    def test_markdown_to_html_with_table(self):
        """测试包含表格的 Markdown"""
        converter = WeChatHTMLConverter()
        markdown = "| 列1 | 列2 |\n|-----|-----|\n| 值1 | 值2 |"
        html = converter.markdown_to_html(markdown)
        assert "列1" in html
        assert "值1" in html

    def test_extract_images(self):
        """测试提取图片"""
        converter = WeChatHTMLConverter()
        html = '<img src="image1.jpg" /><img src="image2.png" />'
        images = converter.extract_images(html)
        assert len(images) == 2
        assert "image1.jpg" in images
        assert "image2.png" in images

    def test_replace_images(self):
        """测试替换图片"""
        converter = WeChatHTMLConverter()
        html = '<img src="old.jpg" />'
        replacements = {"old.jpg": "new.jpg"}
        result = converter.replace_images(html, replacements)
        assert "new.jpg" in result
        assert "old.jpg" not in result

    def test_theme_support(self):
        """测试主题支持"""
        converter_default = WeChatHTMLConverter(theme="default")
        converter_blue = WeChatHTMLConverter(theme="refined-blue")
        
        markdown = "# 测试"
        html_default = converter_default.markdown_to_html(markdown)
        html_blue = converter_blue.markdown_to_html(markdown)
        
        # 不同主题应该产生不同的样式
        assert html_default != html_blue
