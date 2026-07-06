"""添加搜索与对话相关模型

Revision ID: 20260706_1200_008
Revises: 20260706_1100_007
Create Date: 2026-07-06 12:00:00

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '20260706_1200_008'
down_revision: Union[str, None] = '20260706_1100_007'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 创建 search_sessions 表
    op.create_table(
        'search_sessions',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('user_id', sa.String(length=36), nullable=True),
        sa.Column('session_id', sa.String(length=100), nullable=False),
        sa.Column('title', sa.String(length=200), nullable=True),
        sa.Column('total_messages', sa.Integer(), nullable=False),
        sa.Column('total_tokens', sa.Integer(), nullable=False),
        sa.Column('is_active', sa.Boolean(), nullable=False),
        sa.Column('is_deleted', sa.Boolean(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('last_message_at', sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint('id'),
        comment='搜索会话表'
    )
    op.create_index(op.f('idx_search_session_user_id'), 'search_sessions', ['user_id'], unique=False)
    op.create_index(op.f('idx_search_session_session_id'), 'search_sessions', ['session_id'], unique=True)
    op.create_index(op.f('idx_search_session_is_active'), 'search_sessions', ['is_active'], unique=False)
    op.create_index(op.f('idx_search_session_created_at'), 'search_sessions', ['created_at'], unique=False)

    # 创建 chat_messages 表
    op.create_table(
        'chat_messages',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('session_id', sa.Integer(), nullable=False),
        sa.Column('role', sa.String(length=20), nullable=False),
        sa.Column('content', sa.Text(), nullable=False),
        sa.Column('search_results', postgresql.JSON(), nullable=True),
        sa.Column('sources', postgresql.JSON(), nullable=True),
        sa.Column('prompt_tokens', sa.Integer(), nullable=True),
        sa.Column('completion_tokens', sa.Integer(), nullable=True),
        sa.Column('total_tokens', sa.Integer(), nullable=True),
        sa.Column('model', sa.String(length=50), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['session_id'], ['search_sessions.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        comment='聊天消息表'
    )
    op.create_index(op.f('idx_chat_message_session_id'), 'chat_messages', ['session_id'], unique=False)
    op.create_index(op.f('idx_chat_message_role'), 'chat_messages', ['role'], unique=False)
    op.create_index(op.f('idx_chat_message_created_at'), 'chat_messages', ['created_at'], unique=False)

    # 创建 search_indices 表
    op.create_table(
        'search_indices',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('index_name', sa.String(length=100), nullable=False),
        sa.Column('content_type', sa.String(length=50), nullable=False),
        sa.Column('content_id', sa.String(length=36), nullable=False),
        sa.Column('is_indexed', sa.Boolean(), nullable=False),
        sa.Column('index_error', sa.Text(), nullable=True),
        sa.Column('is_vectorized', sa.Boolean(), nullable=False),
        sa.Column('vector_error', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('indexed_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('vectorized_at', sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint('id'),
        comment='搜索索引记录表'
    )
    op.create_index(op.f('idx_search_index_content'), 'search_indices', ['content_type', 'content_id'], unique=True)
    op.create_index(op.f('idx_search_index_is_indexed'), 'search_indices', ['is_indexed'], unique=False)
    op.create_index(op.f('idx_search_index_is_vectorized'), 'search_indices', ['is_vectorized'], unique=False)

    # 创建 search_suggestions 表
    op.create_table(
        'search_suggestions',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('keyword', sa.String(length=200), nullable=False),
        sa.Column('category', sa.String(length=50), nullable=True),
        sa.Column('search_count', sa.Integer(), nullable=False),
        sa.Column('click_count', sa.Integer(), nullable=False),
        sa.Column('source', sa.String(length=50), nullable=False),
        sa.Column('is_active', sa.Boolean(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('last_searched_at', sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint('id'),
        comment='搜索建议表'
    )
    op.create_index(op.f('idx_search_suggestion_keyword'), 'search_suggestions', ['keyword'], unique=False)
    op.create_index(op.f('idx_search_suggestion_category'), 'search_suggestions', ['category'], unique=False)
    op.create_index(op.f('idx_search_suggestion_search_count'), 'search_suggestions', ['search_count'], unique=False)
    op.create_index(op.f('idx_search_suggestion_is_active'), 'search_suggestions', ['is_active'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('idx_search_suggestion_is_active'), table_name='search_suggestions')
    op.drop_index(op.f('idx_search_suggestion_search_count'), table_name='search_suggestions')
    op.drop_index(op.f('idx_search_suggestion_category'), table_name='search_suggestions')
    op.drop_index(op.f('idx_search_suggestion_keyword'), table_name='search_suggestions')
    op.drop_table('search_suggestions')
    
    op.drop_index(op.f('idx_search_index_is_vectorized'), table_name='search_indices')
    op.drop_index(op.f('idx_search_index_is_indexed'), table_name='search_indices')
    op.drop_index(op.f('idx_search_index_content'), table_name='search_indices')
    op.drop_table('search_indices')
    
    op.drop_index(op.f('idx_chat_message_created_at'), table_name='chat_messages')
    op.drop_index(op.f('idx_chat_message_role'), table_name='chat_messages')
    op.drop_index(op.f('idx_chat_message_session_id'), table_name='chat_messages')
    op.drop_table('chat_messages')
    
    op.drop_index(op.f('idx_search_session_created_at'), table_name='search_sessions')
    op.drop_index(op.f('idx_search_session_is_active'), table_name='search_sessions')
    op.drop_index(op.f('idx_search_session_session_id'), table_name='search_sessions')
    op.drop_index(op.f('idx_search_session_user_id'), table_name='search_sessions')
    op.drop_table('search_sessions')
