"""添加内容管理、新闻采集、AI 处理模型

包含: categories, tags, blog_tags, blogs, projects, pages, files,
news_sources, news_articles, prompt_templates, ai_model_configs 表。
同时为 users 表添加 avatar_url, bio, daily_ai_quota 字段。

Revision ID: 20260709_1000_012
Revises: 20260707_1700_011
Create Date: 2026-07-09 10:00:00

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = '20260709_1000_012'
down_revision: Union[str, None] = '20260707_1700_011'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. 为 users 表添加新字段
    op.add_column('users', sa.Column('avatar_url', sa.String(length=500), nullable=True, comment='头像 URL'))
    op.add_column('users', sa.Column('bio', sa.Text(), nullable=True, comment='个人简介'))
    op.add_column('users', sa.Column('daily_ai_quota', sa.Integer(), nullable=True, server_default='50', comment='每日 AI 调用额度'))

    # 2. 分类表
    op.create_table(
        'categories',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('name', sa.String(length=100), nullable=False, comment='分类名称'),
        sa.Column('slug', sa.String(length=100), nullable=False, comment='URL 标识'),
        sa.Column('description', sa.String(length=500), nullable=True),
        sa.Column('sort_order', sa.Integer(), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('name'),
        sa.UniqueConstraint('slug'),
        comment='分类表'
    )
    op.create_index('idx_categories_slug', 'categories', ['slug'])

    # 3. 标签表
    op.create_table(
        'tags',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('name', sa.String(length=100), nullable=False, comment='标签名称'),
        sa.Column('slug', sa.String(length=100), nullable=False, comment='URL 标识'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('name'),
        sa.UniqueConstraint('slug'),
        comment='标签表'
    )
    op.create_index('idx_tags_slug', 'tags', ['slug'])

    # 4. 博客文章表 (需在 blog_tags 之前创建，因为 blog_tags 引用 blogs.id)
    op.create_table(
        'blogs',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('title', sa.String(length=200), nullable=False, comment='标题'),
        sa.Column('slug', sa.String(length=200), nullable=False, comment='URL 标识'),
        sa.Column('summary', sa.String(length=500), nullable=True),
        sa.Column('content', sa.Text(), nullable=False, comment='正文 (Markdown)'),
        sa.Column('category_id', sa.Integer(), nullable=True, comment='分类 ID'),
        sa.Column('status', sa.String(length=20), nullable=True, comment='状态: draft/published/archived'),
        sa.Column('visible', sa.Boolean(), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=True),
        sa.Column('cover_url', sa.String(length=500), nullable=True),
        sa.Column('reading_time', sa.Integer(), nullable=True),
        sa.Column('view_count', sa.Integer(), nullable=True),
        sa.Column('seo_title', sa.String(length=200), nullable=True),
        sa.Column('seo_description', sa.String(length=500), nullable=True),
        sa.Column('seo_keywords', sa.String(length=500), nullable=True),
        sa.Column('published_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('created_by', sa.Integer(), nullable=True, comment='创建者 ID'),
        sa.ForeignKeyConstraint(['category_id'], ['categories.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['created_by'], ['users.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('slug'),
        comment='博客文章表'
    )
    op.create_index('idx_blog_title', 'blogs', ['title'])
    op.create_index('idx_blog_slug', 'blogs', ['slug'])
    op.create_index('idx_blog_status', 'blogs', ['status'])
    op.create_index('idx_blog_category_id', 'blogs', ['category_id'])
    op.create_index('idx_blog_published_at', 'blogs', ['published_at'])
    op.create_index('idx_blog_created_by', 'blogs', ['created_by'])
    op.create_index('idx_blog_status_visible', 'blogs', ['status', 'visible'])

    # 5b. 博客-标签关联表 (在 blogs 表之后创建)
    op.create_table(
        'blog_tags',
        sa.Column('blog_id', sa.Integer(), nullable=False),
        sa.Column('tag_id', sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(['blog_id'], ['blogs.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['tag_id'], ['tags.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('blog_id', 'tag_id'),
        comment='博客-标签关联表'
    )
    op.create_index('idx_blog_tags_blog_id', 'blog_tags', ['blog_id'])
    op.create_index('idx_blog_tags_tag_id', 'blog_tags', ['tag_id'])

    # 6. 项目表
    op.create_table(
        'projects',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('title', sa.String(length=200), nullable=False, comment='项目名称'),
        sa.Column('slug', sa.String(length=200), nullable=False, comment='URL 标识'),
        sa.Column('description', sa.Text(), nullable=False, comment='项目描述'),
        sa.Column('content', sa.Text(), nullable=True, comment='项目详情 (Markdown)'),
        sa.Column('tech_stack', sa.JSON(), nullable=True, comment='技术栈标签列表'),
        sa.Column('github_url', sa.String(length=500), nullable=True),
        sa.Column('demo_url', sa.String(length=500), nullable=True),
        sa.Column('cover_url', sa.String(length=500), nullable=True),
        sa.Column('status', sa.String(length=20), nullable=True),
        sa.Column('visible', sa.Boolean(), nullable=True),
        sa.Column('featured', sa.Boolean(), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=True),
        sa.Column('order_index', sa.Integer(), nullable=True),
        sa.Column('stars', sa.Integer(), nullable=True),
        sa.Column('start_date', sa.Date(), nullable=True),
        sa.Column('end_date', sa.Date(), nullable=True),
        sa.Column('published_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('created_by', sa.Integer(), nullable=True),
        sa.ForeignKeyConstraint(['created_by'], ['users.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('slug'),
        comment='项目表'
    )
    op.create_index('idx_project_title', 'projects', ['title'])
    op.create_index('idx_project_slug', 'projects', ['slug'])
    op.create_index('idx_project_featured', 'projects', ['featured'])
    op.create_index('idx_project_published_at', 'projects', ['published_at'])
    op.create_index('idx_project_status_visible', 'projects', ['status', 'visible'])

    # 7. 页面表
    op.create_table(
        'pages',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('title', sa.String(length=200), nullable=False, comment='页面标题'),
        sa.Column('slug', sa.String(length=100), nullable=False, comment='页面标识'),
        sa.Column('content', sa.JSON(), nullable=False, comment='页面内容 (JSONB)'),
        sa.Column('seo_title', sa.String(length=200), nullable=True),
        sa.Column('seo_description', sa.String(length=500), nullable=True),
        sa.Column('is_published', sa.Boolean(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('slug'),
        comment='静态页面表'
    )
    op.create_index('idx_page_slug', 'pages', ['slug'])

    # 8. 文件表
    op.create_table(
        'files',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('filename', sa.String(length=255), nullable=False, comment='存储文件名'),
        sa.Column('original_filename', sa.String(length=255), nullable=False, comment='原始文件名'),
        sa.Column('mime_type', sa.String(length=100), nullable=False, comment='MIME 类型'),
        sa.Column('file_size', sa.Integer(), nullable=False, comment='文件大小 (bytes)'),
        sa.Column('content_hash', sa.String(length=64), nullable=True, comment='SHA-256 哈希'),
        sa.Column('storage_key', sa.String(length=500), nullable=False, comment='MinIO/S3 存储键'),
        sa.Column('storage_url', sa.String(length=1000), nullable=False, comment='访问 URL'),
        sa.Column('thumbnail_urls', sa.JSON(), nullable=True, comment='缩略图'),
        sa.Column('uploaded_by', sa.Integer(), nullable=True, comment='上传者 ID'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['uploaded_by'], ['users.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('storage_key'),
        comment='文件表'
    )
    op.create_index('idx_file_content_hash', 'files', ['content_hash'])
    op.create_index('idx_file_uploaded_by', 'files', ['uploaded_by'])

    # 9. 新闻数据源表
    op.create_table(
        'news_sources',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('name', sa.String(length=100), nullable=False, comment='数据源名称'),
        sa.Column('source_type', sa.String(length=20), nullable=False, comment='类型: rss/api/web'),
        sa.Column('url', sa.String(length=2000), nullable=False, comment='数据源 URL'),
        sa.Column('config', sa.JSON(), nullable=True, comment='采集配置'),
        sa.Column('keywords', sa.JSON(), nullable=True, comment='监控关键词'),
        sa.Column('crawl_frequency', sa.String(length=50), nullable=True, comment='采集频率'),
        sa.Column('cron_expression', sa.String(length=100), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=True),
        sa.Column('last_crawled_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('last_status', sa.String(length=20), nullable=True),
        sa.Column('last_error', sa.Text(), nullable=True),
        sa.Column('success_count', sa.Integer(), nullable=True),
        sa.Column('failure_count', sa.Integer(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('name'),
        comment='新闻数据源表'
    )
    op.create_index('idx_news_source_active', 'news_sources', ['is_active'])

    # 10. 新闻文章表
    op.create_table(
        'news_articles',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('source_id', sa.Integer(), nullable=True, comment='数据源 ID'),
        sa.Column('title', sa.String(length=500), nullable=False, comment='标题'),
        sa.Column('original_content', sa.Text(), nullable=False, comment='原始内容 (Markdown)'),
        sa.Column('processed_content', sa.Text(), nullable=True, comment='AI 处理后内容'),
        sa.Column('html_content', sa.Text(), nullable=True),
        sa.Column('source_url', sa.String(length=2000), nullable=False, comment='来源 URL'),
        sa.Column('source_name', sa.String(length=100), nullable=True),
        sa.Column('author', sa.String(length=200), nullable=True),
        sa.Column('published_at', sa.DateTime(timezone=True), nullable=True, comment='原文发布时间'),
        sa.Column('status', sa.String(length=20), nullable=True, comment='状态'),
        sa.Column('keywords', sa.JSON(), nullable=True, comment='关键词列表'),
        sa.Column('ai_summary', sa.Text(), nullable=True),
        sa.Column('ai_titles', sa.JSON(), nullable=True),
        sa.Column('ai_content', sa.JSON(), nullable=True),
        sa.Column('ai_tags', sa.JSON(), nullable=True),
        sa.Column('sentiment', sa.String(length=20), nullable=True),
        sa.Column('wechat_draft_id', sa.String(length=100), nullable=True),
        sa.Column('wechat_media_id', sa.String(length=100), nullable=True),
        sa.Column('retry_count', sa.Integer(), nullable=True),
        sa.Column('workflow_state', sa.JSON(), nullable=True),
        sa.Column('metadata', sa.JSON(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['source_id'], ['news_sources.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id'),
        comment='新闻文章表'
    )
    op.create_index('idx_news_article_title', 'news_articles', ['title'])
    op.create_index('idx_news_article_source_id', 'news_articles', ['source_id'])
    op.create_index('idx_news_article_source_url', 'news_articles', ['source_url'])
    op.create_index('idx_news_article_status', 'news_articles', ['status'])
    op.create_index('idx_news_article_published_at', 'news_articles', ['published_at'])

    # 11. Prompt 模板表
    op.create_table(
        'prompt_templates',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('name', sa.String(length=100), nullable=False, comment='模板名称'),
        sa.Column('description', sa.String(length=500), nullable=True),
        sa.Column('system_prompt', sa.Text(), nullable=True),
        sa.Column('user_prompt', sa.Text(), nullable=False, comment='用户提示模板 (Jinja2)'),
        sa.Column('few_shot_examples', sa.JSON(), nullable=True),
        sa.Column('variables_schema', sa.JSON(), nullable=True),
        sa.Column('version', sa.Integer(), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=True),
        sa.Column('category', sa.String(length=50), nullable=True),
        sa.Column('created_by', sa.Integer(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['created_by'], ['users.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('name'),
        comment='Prompt 模板表'
    )
    op.create_index('idx_prompt_template_name', 'prompt_templates', ['name'])
    op.create_index('idx_prompt_template_category', 'prompt_templates', ['category'])
    op.create_index('idx_prompt_template_active', 'prompt_templates', ['is_active'])

    # 12. AI 模型配置表
    op.create_table(
        'ai_model_configs',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('name', sa.String(length=100), nullable=False, comment='模型配置名称'),
        sa.Column('provider', sa.String(length=50), nullable=False, comment='提供商'),
        sa.Column('model_name', sa.String(length=100), nullable=False, comment='模型名称'),
        sa.Column('api_key', sa.String(length=500), nullable=True),
        sa.Column('base_url', sa.String(length=500), nullable=True),
        sa.Column('is_default', sa.Boolean(), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=True),
        sa.Column('priority', sa.Integer(), nullable=True),
        sa.Column('max_tokens', sa.Integer(), nullable=True),
        sa.Column('temperature', sa.Float(), nullable=True),
        sa.Column('config', sa.JSON(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('name'),
        comment='AI 模型配置表'
    )
    op.create_index('idx_ai_model_config_provider', 'ai_model_configs', ['provider'])
    op.create_index('idx_ai_model_config_active', 'ai_model_configs', ['is_active'])
    op.create_index('idx_ai_model_config_default', 'ai_model_configs', ['is_default'])


def downgrade() -> None:
    op.drop_table('ai_model_configs')
    op.drop_table('prompt_templates')
    op.drop_table('news_articles')
    op.drop_table('news_sources')
    op.drop_table('files')
    op.drop_table('pages')
    op.drop_table('projects')
    op.drop_table('blog_tags')
    op.drop_table('blogs')
    op.drop_table('tags')
    op.drop_table('categories')

    # 移除 users 表新增字段
    op.drop_column('users', 'daily_ai_quota')
    op.drop_column('users', 'bio')
    op.drop_column('users', 'avatar_url')
