"""博客模型单元测试"""

import pytest
from wxai.models.blog import Blog, Category, Tag


def test_category_creation():
    """测试分类创建"""
    category = Category(
        name="技术",
        slug="tech",
        description="技术相关文章"
    )
    assert category.name == "技术"
    assert category.slug == "tech"
    assert category.is_active is True
    assert category.sort_order == 0


def test_tag_creation():
    """测试标签创建"""
    tag = Tag(
        name="Python",
        slug="python",
        description="Python 编程语言"
    )
    assert tag.name == "Python"
    assert tag.slug == "python"
    assert tag.is_active is True


def test_blog_creation():
    """测试博客创建"""
    blog = Blog(
        title="测试文章",
        slug="test-article",
        content="这是一篇测试文章的内容",
        author_id="test-user-id"
    )
    assert blog.title == "测试文章"
    assert blog.slug == "test-article"
    assert blog.status == "draft"
    assert blog.view_count == 0
    assert blog.like_count == 0


def test_blog_reading_time_calculation():
    """测试阅读时间计算"""
    # 中文内容（约 600 字）
    blog_chinese = Blog(
        title="中文文章",
        slug="chinese-article",
        content="这是一篇中文文章。" * 100,  # 约 600 字
        author_id="test-user-id"
    )
    reading_time = blog_chinese.calculate_reading_time()
    assert reading_time == 2  # 600 / 300 = 2 分钟

    # 英文内容（约 400 词）
    blog_english = Blog(
        title="English Article",
        slug="english-article",
        content="This is an English article. " * 100,  # 约 400 词
        author_id="test-user-id"
    )
    reading_time = blog_english.calculate_reading_time()
    assert reading_time == 2  # 400 / 200 = 2 分钟

    # 混合内容
    blog_mixed = Blog(
        title="混合文章",
        slug="mixed-article",
        content="中文内容 " * 50 + "English content " * 50,
        author_id="test-user-id"
    )
    reading_time = blog_mixed.calculate_reading_time()
    assert reading_time >= 1  # 至少 1 分钟


def test_blog_slug_generation():
    """测试 slug 生成"""
    blog = Blog(
        title="Hello World! This is a Test",
        slug="test",
        content="内容",
        author_id="test-user-id"
    )
    generated_slug = blog.generate_slug("Test Title with Spaces!")
    assert generated_slug == "test-title-with-spaces"


def test_blog_status_methods():
    """测试博客状态方法"""
    blog = Blog(
        title="测试",
        slug="test",
        content="内容",
        author_id="test-user-id"
    )
    
    # 草稿状态
    assert blog.is_draft() is True
    assert blog.is_published() is False
    
    # 发布状态
    blog.status = "published"
    from datetime import datetime
    blog.published_at = datetime.now()
    assert blog.is_published() is True
    assert blog.is_draft() is False
