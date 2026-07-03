"""添加新闻采集模型

Revision ID: 20260703_1700_004
Revises: 20260703_1600_003_add_content_models
Create Date: 2026-07-03 17:00:00

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '20260703_1700_004'
down_revision: Union[str, None] = '20260703_1600_003_add_content_models'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 创建新闻数据源表
    op.create_table(
        'news_sources',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('name', sa.String(length=200), nullable=False, comment='数据源名称'),
        sa.Column('url', sa.String(length=500), nullable=False, comment='数据源URL（RSS/网页）'),
        sa.Column('source_type', sa.String(length=50), nullable=False, comment='数据源类型：rss/html/api'),
        sa.Column('selector_title', sa.String(length=500), nullable=True, comment='标题选择器'),
        sa.Column('selector_content', sa.Text(), nullable=True, comment='正文选择器'),
        sa.Column('selector_author', sa.String(length=500), nullable=True, comment='作者选择器'),
        sa.Column('selector_time', sa.String(length=500), nullable=True, comment='时间选择器'),
        sa.Column('selector_image', sa.String(length=500), nullable=True, comment='图片选择器'),
        sa.Column('headers', postgresql.JSON(), nullable=True, comment='请求头'),
        sa.Column('encoding', sa.String(length=50), nullable=True, comment='编码'),
        sa.Column('timeout', sa.Integer(), nullable=False, server_default='30', comment='超时时间（秒）'),
        sa.Column('keywords', postgresql.JSON(), nullable=True, comment='关键词列表'),
        sa.Column('keyword_match_mode', sa.String(length=20), nullable=False, server_default='any', comment='匹配模式：any/all/exact'),
        sa.Column('category', sa.String(length=100), nullable=True, comment='默认分类'),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default='true', comment='是否启用'),
        sa.Column('priority', sa.Integer(), nullable=False, server_default='0', comment='优先级'),
        sa.Column('success_count', sa.Integer(), nullable=False, server_default='0', comment='成功采集次数'),
        sa.Column('failure_count', sa.Integer(), nullable=False, server_default='0', comment='失败采集次数'),
        sa.Column('last_crawl_time', sa.DateTime(), nullable=True, comment='最后采集时间'),
        sa.Column('last_error', sa.Text(), nullable=True, comment='最后错误信息'),
        sa.Column('created_at', sa.DateTime(), server_default=sa.text('now()'), nullable=False, comment='创建时间'),
        sa.Column('updated_at', sa.DateTime(), server_default=sa.text('now()'), nullable=False, comment='更新时间'),
        sa.PrimaryKeyConstraint('id'),
        comment='新闻数据源配置表'
    )
    op.create_index('idx_news_source_active', 'news_sources', ['is_active'])
    op.create_index('idx_news_source_priority', 'news_sources', ['priority'])

    # 创建新闻文章表
    op.create_table(
        'news_articles',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('source_id', sa.Integer(), nullable=False, comment='数据源ID'),
        sa.Column('original_url', sa.String(length=1000), nullable=False, comment='原始URL'),
        sa.Column('original_title', sa.String(length=500), nullable=False, comment='原始标题'),
        sa.Column('title', sa.String(length=500), nullable=False, comment='清洗后标题'),
        sa.Column('content', sa.Text(), nullable=False, comment='清洗后正文（Markdown）'),
        sa.Column('author', sa.String(length=200), nullable=True, comment='作者'),
        sa.Column('publish_time', sa.DateTime(), nullable=True, comment='发布时间'),
        sa.Column('images', postgresql.JSON(), nullable=True, comment='图片URL列表'),
        sa.Column('cover_image', sa.String(length=500), nullable=True, comment='封面图URL'),
        sa.Column('url_hash', sa.String(length=64), nullable=False, comment='URL的SHA256哈希'),
        sa.Column('title_hash', sa.String(length=64), nullable=False, comment='标题的SHA256哈希'),
        sa.Column('content_hash', sa.String(length=64), nullable=True, comment='正文的SimHash'),
        sa.Column('matched_keywords', postgresql.JSON(), nullable=True, comment='命中的关键词'),
        sa.Column('keyword_score', sa.Float(), nullable=True, comment='关键词匹配得分'),
        sa.Column('category', sa.String(length=100), nullable=True, comment='文章分类'),
        sa.Column('language', sa.String(length=10), nullable=True, comment='文章语言（ISO 639-1）'),
        sa.Column('status', sa.String(length=20), nullable=False, server_default='pending', comment='状态：pending/processing/completed/failed'),
        sa.Column('error_message', sa.Text(), nullable=True, comment='错误信息'),
        sa.Column('ai_processed', sa.Boolean(), nullable=False, server_default='false', comment='是否已AI处理'),
        sa.Column('ai_generated_id', sa.Integer(), nullable=True, comment='AI生成文章ID'),
        sa.Column('wechat_published', sa.Boolean(), nullable=False, server_default='false', comment='是否已发布到微信'),
        sa.Column('wechat_draft_id', sa.String(length=100), nullable=True, comment='微信草稿ID'),
        sa.Column('created_at', sa.DateTime(), server_default=sa.text('now()'), nullable=False, comment='创建时间'),
        sa.Column('updated_at', sa.DateTime(), server_default=sa.text('now()'), nullable=False, comment='更新时间'),
        sa.ForeignKeyConstraint(['source_id'], ['news_sources.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        comment='新闻文章表'
    )
    op.create_index('idx_news_article_url_hash', 'news_articles', ['url_hash'], unique=True)
    op.create_index('idx_news_article_title_hash', 'news_articles', ['title_hash'])
    op.create_index('idx_news_article_status', 'news_articles', ['status'])
    op.create_index('idx_news_article_created_at', 'news_articles', ['created_at'])
    op.create_index('idx_news_article_ai_processed', 'news_articles', ['ai_processed'])


def downgrade() -> None:
    op.drop_index('idx_news_article_ai_processed', table_name='news_articles')
    op.drop_index('idx_news_article_created_at', table_name='news_articles')
    op.drop_index('idx_news_article_status', table_name='news_articles')
    op.drop_index('idx_news_article_title_hash', table_name='news_articles')
    op.drop_index('idx_news_article_url_hash', table_name='news_articles')
    op.drop_table('news_articles')
    
    op.drop_index('idx_news_source_priority', table_name='news_sources')
    op.drop_index('idx_news_source_active', table_name='news_sources')
    op.drop_table('news_sources')
