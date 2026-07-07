"""Add quota usage table

Revision ID: 20260707_1700_011
Revises: 20260707_1600_010
Create Date: 2026-07-07 17:00:00

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '20260707_1700_011'
down_revision: Union[str, None] = '20260707_1600_010'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'quota_usages',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('user_id', sa.String(length=100), nullable=False, comment='用户 ID'),
        sa.Column('role', sa.String(length=50), nullable=False, comment='用户角色'),
        sa.Column('tokens_used', sa.Integer(), nullable=False, server_default='0', comment='使用的 token 数'),
        sa.Column('request_count', sa.Integer(), nullable=False, server_default='0', comment='请求次数'),
        sa.Column('usage_date', sa.DateTime(), nullable=False, comment='使用日期'),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.text('now()'), comment='创建时间'),
        sa.Column('updated_at', sa.DateTime(), nullable=False, server_default=sa.text('now()'), comment='更新时间'),
        sa.PrimaryKeyConstraint('id'),
        comment='额度使用记录表'
    )
    
    op.create_index('idx_user_date', 'quota_usages', ['user_id', 'usage_date'], unique=False)


def downgrade() -> None:
    op.drop_index('idx_user_date', table_name='quota_usages')
    op.drop_table('quota_usages')
