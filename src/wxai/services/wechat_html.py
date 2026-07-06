"""微信 Markdown→HTML 转换服务"""

import re
from typing import Any

import markdown
from bs4 import BeautifulSoup
from structlog import get_logger

logger = get_logger(__name__)


# 微信主题配置
WECHAT_THEMES = {
    "default": {
        "font_size": "15.5px",
        "line_height": "1.85",
        "color": "#3f3f3f",
        "heading_color": "#2e2e2e",
        "link_color": "#576b95",
        "code_bg": "#f6f8fa",
        "quote_border": "#dfe2e5",
        "quote_bg": "#f6f8fa",
    },
    "refined-blue": {
        "font_size": "15.5px",
        "line_height": "1.85",
        "color": "#333333",
        "heading_color": "#1a73e8",
        "link_color": "#1a73e8",
        "code_bg": "#f8f9fa",
        "quote_border": "#1a73e8",
        "quote_bg": "#f8f9fa",
    },
    "minimal-mono": {
        "font_size": "15px",
        "line_height": "1.8",
        "color": "#24292e",
        "heading_color": "#24292e",
        "link_color": "#0366d6",
        "code_bg": "#f6f8fa",
        "quote_border": "#dfe2e5",
        "quote_bg": "#f6f8fa",
    },
    "news-bold": {
        "font_size": "16px",
        "line_height": "1.75",
        "color": "#222222",
        "heading_color": "#d32f2f",
        "link_color": "#1976d2",
        "code_bg": "#f5f5f5",
        "quote_border": "#d32f2f",
        "quote_bg": "#fff3e0",
    },
}


class WeChatHTMLConverter:
    """微信 HTML 转换器"""

    def __init__(self, theme: str = "default"):
        """
        初始化转换器

        Args:
            theme: 主题名称
        """
        self.theme = WECHAT_THEMES.get(theme, WECHAT_THEMES["default"])
        logger.info("WeChatHTMLConverter initialized", theme=theme)

    def markdown_to_html(self, markdown_text: str) -> str:
        """
        将 Markdown 转换为微信兼容的 HTML

        Args:
            markdown_text: Markdown 文本

        Returns:
            微信兼容的 HTML
        """
        # Markdown 扩展配置
        extensions = [
            "tables",  # 表格支持
            "fenced_code",  # 代码块支持
            "codehilite",  # 代码高亮
            "toc",  # 目录
            "sane_lists",  # 改进的列表处理
            "nl2br",  # 换行转 <br>
        ]

        # 转换 Markdown 为 HTML
        html = markdown.markdown(markdown_text, extensions=extensions)

        # 处理 HTML 以适配微信公众号
        html = self._process_html_for_wechat(html)

        return html

    def _process_html_for_wechat(self, html: str) -> str:
        """
        处理 HTML 格式，适配微信公众号显示

        Args:
            html: 原始 HTML

        Returns:
            处理后的 HTML
        """
        # 1. 转换标题标签为带样式的段落标签
        html = self._convert_headings(html)

        # 2. 处理超链接标签（微信公众号不支持外部链接）
        html = self._convert_links(html)

        # 3. 清理列表项之间的多余换行符
        html = self._clean_lists(html)

        # 4. 清理表格标签周围的多余换行
        html = self._clean_tables(html)

        # 5. 清理段落标签之间的多余空白
        html = self._clean_paragraphs(html)

        # 6. 清理块引用标签周围的空白
        html = self._clean_blockquotes(html)

        # 7. 应用主题样式
        html = self._apply_theme_styles(html)

        return html

    def _convert_headings(self, html: str) -> str:
        """转换标题标签"""
        theme = self.theme

        # H1 - 大标题
        html = re.sub(
            r'<h1[^>]*>(.*?)</h1>',
            f'<p style="font-size: 24px; font-weight: bold; color: {theme["heading_color"]}; margin: 16px 0 12px 0;">\\1</p>',
            html,
        )

        # H2 - 二级标题
        html = re.sub(
            r'<h2[^>]*>(.*?)</h2>',
            f'<p style="font-size: 20px; font-weight: bold; color: {theme["heading_color"]}; margin: 14px 0 10px 0;">\\1</p>',
            html,
        )

        # H3 - 三级标题
        html = re.sub(
            r'<h3[^>]*>(.*?)</h3>',
            f'<p style="font-size: 18px; font-weight: bold; color: {theme["heading_color"]}; margin: 12px 0 8px 0;">\\1</p>',
            html,
        )

        # H4 - 四级标题
        html = re.sub(
            r'<h4[^>]*>(.*?)</h4>',
            f'<p style="font-size: 16px; font-weight: bold; color: {theme["heading_color"]}; margin: 10px 0 6px 0;">\\1</p>',
            html,
        )

        # H5, H6 - 小标题
        html = re.sub(
            r'<h[56][^>]*>(.*?)</h[56]>',
            f'<p style="font-size: 14px; font-weight: bold; color: {theme["heading_color"]}; margin: 8px 0 4px 0;">\\1</p>',
            html,
        )

        return html

    def _convert_links(self, html: str) -> str:
        """转换超链接标签"""

        def replace_link(match: re.Match) -> str:
            url = match.group(1)
            text = match.group(2)
            # 如果链接文本就是 URL，只显示一次
            if text.strip() == url.strip():
                return f"🔗 {url}"
            else:
                return f"{text} 🔗 {url}"

        html = re.sub(r'<a[^>]*href=["\']([^"\']*)["\'][^>]*>(.*?)</a>', replace_link, html)
        return html

    def _clean_lists(self, html: str) -> str:
        """清理列表项之间的多余换行符"""
        html = re.sub(r"</li>\s*\n\s*<li>", "</li><li>", html)
        html = re.sub(r"<ul>\s*\n\s*<li>", "<ul><li>", html)
        html = re.sub(r"</li>\s*\n\s*</ul>", "</li></ul>", html)
        html = re.sub(r"<ol>\s*\n\s*<li>", "<ol><li>", html)
        html = re.sub(r"</li>\s*\n\s*</ol>", "</li></ol>", html)
        return html

    def _clean_tables(self, html: str) -> str:
        """清理表格标签周围的多余换行"""
        html = re.sub(r"<table>\s*\n\s*", "<table>", html)
        html = re.sub(r"\s*\n\s*</table>", "</table>", html)
        html = re.sub(r"<tr>\s*\n\s*", "<tr>", html)
        html = re.sub(r"\s*\n\s*</tr>", "</tr>", html)
        return html

    def _clean_paragraphs(self, html: str) -> str:
        """清理段落标签之间的多余空白"""
        html = re.sub(r"</p>\s*\n\s*\n\s*<p>", "</p>\n<p>", html)
        return html

    def _clean_blockquotes(self, html: str) -> str:
        """清理块引用标签周围的空白"""
        html = re.sub(r"<blockquote>\s*\n\s*", "<blockquote>", html)
        html = re.sub(r"\s*\n\s*</blockquote>", "</blockquote>", html)
        return html

    def _apply_theme_styles(self, html: str) -> str:
        """应用主题样式"""
        theme = self.theme

        # 为段落添加基础样式
        html = re.sub(
            r"<p>(?!<)",
            f'<p style="font-size: {theme["font_size"]}; line-height: {theme["line_height"]}; color: {theme["color"]}; margin: 10px 0;">',
            html,
        )

        # 为代码块添加样式
        html = re.sub(
            r'<pre><code[^>]*>',
            f'<pre style="background-color: {theme["code_bg"]}; padding: 10px; border-radius: 4px; overflow-x: auto;"><code style="font-family: monospace;">',
            html,
        )

        # 为块引用添加样式
        html = re.sub(
            r"<blockquote>",
            f'<blockquote style="border-left: 4px solid {theme["quote_border"]}; background-color: {theme["quote_bg"]}; padding: 10px 15px; margin: 10px 0;">',
            html,
        )

        # 为表格添加样式
        html = re.sub(
            r"<table>",
            '<table style="width: 100%; border-collapse: collapse; margin: 10px 0;">',
            html,
        )
        html = re.sub(
            r"<td>",
            '<td style="border: 1px solid #ddd; padding: 8px;">',
            html,
        )
        html = re.sub(
            r"<th>",
            '<th style="border: 1px solid #ddd; padding: 8px; background-color: #f5f5f5;">',
            html,
        )

        return html

    def extract_images(self, html: str) -> list[str]:
        """
        从 HTML 中提取所有图片 URL

        Args:
            html: HTML 内容

        Returns:
            图片 URL 列表
        """
        soup = BeautifulSoup(html, "html.parser")
        return [img["src"] for img in soup.find_all("img") if "src" in img.attrs]

    def replace_images(self, html: str, replacements: dict[str, str]) -> str:
        """
        替换 HTML 中的图片 URL

        Args:
            html: HTML 内容
            replacements: 替换映射 {old_url: new_url}

        Returns:
            替换后的 HTML
        """
        for old_url, new_url in replacements.items():
            html = html.replace(old_url, new_url)
        return html
