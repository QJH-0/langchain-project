"""添加微信发布相关模型

Revision ID: 20260706_1000_006
Revises: 20260703_1700_005
Create Date: 2026-07-06 10:00:00

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '20260706_1000_006'
down_revision: Union[str, None] = '20260703_1700_005'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 创建 wechat_accounts 表
    op.create_table(
        'wechat_accounts',
        sa.Column('id', sa.String(length=36), nullable=False),
        sa.Column('name', sa.String(length=100), nullable=False),
        sa.Column('app_id', sa.String(length=100), nullable=False),
        sa.Column('app_secret', sa.String(length=200), nullable=False),
        sa.Column('author', sa.String(length=50), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=False),
        sa.Column('access_token', sa.String(length=500), nullable=True),
        sa.Column('token_expires_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('last_sync_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('app_id'),
        comment='微信公众号账号配置表'
    )
    op.create_index(op.f('ix_wechat_accounts_app_id'), 'wechat_accounts', ['app_id'], unique=True)

    # 创建 wechat_drafts 表
    op.create_table(
        'wechat_drafts',
        sa.Column('id', sa.String(length=36), nullable=False),
        sa.Column('account_id', sa.String(length=36), nullable=False),
        sa.Column('wechat_media_id', sa.String(length=100), nullable=True),
        sa.Column('title', sa.String(length=200), nullable=False),
        sa.Column('author', sa.String(length=50), nullable=True),
        sa.Column('digest', sa.String(length=500), nullable=True),
        sa.Column('content', sa.Text(), nullable=False),
        sa.Column('cover_image_url', sa.String(length=500), nullable=True),
        sa.Column('thumb_media_id', sa.String(length=100), nullable=True),
        sa.Column('show_cover_pic', sa.Boolean(), nullable=False),
        sa.Column('status', sa.Enum('draft', 'pending_review', 'approved', 'published', 'failed', 'scheduled', name='draftstatus'), nullable=False),
        sa.Column('publish_time', sa.DateTime(timezone=True), nullable=True),
        sa.Column('scheduled_time', sa.DateTime(timezone=True), nullable=True),
        sa.Column('error_message', sa.Text(), nullable=True),
        sa.Column('retry_count', sa.Integer(), nullable=False),
        sa.Column('metadata', postgresql.JSON(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['account_id'], ['wechat_accounts.id'], ),
        sa.PrimaryKeyConstraint('id'),
        comment='微信草稿记录表'
    )
    op.create_index(op.f('ix_wechat_drafts_account_id'), 'wechat_drafts', ['account_id'], unique=False)
    op.create_index(op.f('ix_wechat_drafts_scheduled_time'), 'wechat_drafts', ['scheduled_time'], unique=False)
    op.create_index(op.f('ix_wechat_drafts_status'), 'wechat_drafts', ['status'], unique=False)
    op.create_index(op.f('ix_wechat_drafts_wechat_media_id'), 'wechat_drafts', ['wechat_media_id'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_wechat_drafts_wechat_media_id'), table_name='wechat_drafts')
    op.drop_index(op.f('ix_wechat_drafts_status'), table_name='wechat_drafts')
    op.drop_index(op.f('ix_wechat_drafts_scheduled_time'), table_name='wechat_drafts')
    op.drop_index(op.f('ix_wechat_drafts_account_id'), table_name='wechat_drafts')
    op.drop_table('wechat_drafts')
    
    op.drop_index(op.f('ix_wechat_accounts_app_id'), table_name='wechat_accounts')
    op.drop_table('wechat_accounts')
