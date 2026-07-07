"""Add auth fields to MCP server configs

Revision ID: 20260707_1600_010
Revises: 20260707_1500_009
Create Date: 2026-07-07 16:00:00

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '20260707_1600_010'
down_revision: Union[str, None] = '20260707_1500_009'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 添加认证类型枚举
    auth_type_enum = sa.Enum('none', 'bearer_token', 'api_key', 'basic_auth', name='authtype')
    auth_type_enum.create(op.get_bind())

    # 添加认证字段
    op.add_column('mcp_server_configs', sa.Column('auth_type', auth_type_enum, nullable=False, server_default='none', comment='认证类型'))
    op.add_column('mcp_server_configs', sa.Column('auth_config', sa.JSON(), nullable=True, comment='认证配置（token、api_key、username/password等）'))


def downgrade() -> None:
    # 删除认证字段
    op.drop_column('mcp_server_configs', 'auth_config')
    op.drop_column('mcp_server_configs', 'auth_type')

    # 删除认证类型枚举
    auth_type_enum = sa.Enum('none', 'bearer_token', 'api_key', 'basic_auth', name='authtype')
    auth_type_enum.drop(op.get_bind())
