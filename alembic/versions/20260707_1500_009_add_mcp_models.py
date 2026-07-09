"""Add MCP models

Revision ID: 20260707_1500_009
Revises: 20260706_1200_008
Create Date: 2026-07-07 15:00:00

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '20260707_1500_009'
down_revision = '20260706_1200_008'
branch_labels = None
depends_on = None


def upgrade():
    # 创建 mcp_server_configs 表
    op.create_table(
        'mcp_server_configs',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('name', sa.String(length=100), nullable=False, comment='Server 名称'),
        sa.Column('description', sa.Text(), nullable=True, comment='Server 描述'),
        sa.Column('transport_type', sa.Enum('stdio', 'http', 'sse', name='transporttype'), nullable=False, comment='传输类型'),
        sa.Column('command', sa.Text(), nullable=True, comment='StdIO 命令'),
        sa.Column('url', sa.String(length=500), nullable=True, comment='HTTP/SSE URL'),
        sa.Column('env_vars', postgresql.JSON(), nullable=True, comment='环境变量'),
        sa.Column('status', sa.Enum('active', 'inactive', 'error', 'connecting', name='serverstatus'), nullable=False, server_default='inactive', comment='Server 状态'),
        sa.Column('is_enabled', sa.Boolean(), nullable=False, server_default='true', comment='是否启用'),
        sa.Column('total_tools', sa.Integer(), nullable=False, server_default='0', comment='工具总数'),
        sa.Column('last_health_check', sa.DateTime(), nullable=True, comment='最后健康检查时间'),
        sa.Column('last_error', sa.Text(), nullable=True, comment='最后错误信息'),
        sa.Column('created_at', sa.DateTime(), server_default=sa.text('now()'), nullable=False, comment='创建时间'),
        sa.Column('updated_at', sa.DateTime(), server_default=sa.text('now()'), nullable=False, comment='更新时间'),
        sa.PrimaryKeyConstraint('id'),
        comment='MCP Server 配置表'
    )
    op.create_index(op.f('ix_mcp_server_configs_id'), 'mcp_server_configs', ['id'], unique=False)
    op.create_index(op.f('ix_mcp_server_configs_name'), 'mcp_server_configs', ['name'], unique=False)

    # 创建 mcp_tool_registrations 表
    op.create_table(
        'mcp_tool_registrations',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('server_id', sa.Integer(), nullable=False, comment='Server ID'),
        sa.Column('tool_name', sa.String(length=200), nullable=False, comment='工具名称'),
        sa.Column('tool_description', sa.Text(), nullable=True, comment='工具描述'),
        sa.Column('tool_schema', postgresql.JSON(), nullable=False, comment='工具 Schema'),
        sa.Column('is_cached', sa.Boolean(), nullable=False, server_default='true', comment='是否已缓存'),
        sa.Column('cache_expires_at', sa.DateTime(), nullable=True, comment='缓存过期时间'),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default='true', comment='是否活跃'),
        sa.Column('call_count', sa.Integer(), nullable=False, server_default='0', comment='调用次数'),
        sa.Column('success_count', sa.Integer(), nullable=False, server_default='0', comment='成功次数'),
        sa.Column('error_count', sa.Integer(), nullable=False, server_default='0', comment='错误次数'),
        sa.Column('avg_latency_ms', sa.Integer(), nullable=True, comment='平均延迟（毫秒）'),
        sa.Column('discovered_at', sa.DateTime(), server_default=sa.text('now()'), nullable=False, comment='发现时间'),
        sa.Column('updated_at', sa.DateTime(), server_default=sa.text('now()'), nullable=False, comment='更新时间'),
        sa.ForeignKeyConstraint(['server_id'], ['mcp_server_configs.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        comment='MCP 工具注册表'
    )
    op.create_index(op.f('ix_mcp_tool_registrations_id'), 'mcp_tool_registrations', ['id'], unique=False)
    op.create_index(op.f('ix_mcp_tool_registrations_server_id'), 'mcp_tool_registrations', ['server_id'], unique=False)
    op.create_index(op.f('ix_mcp_tool_registrations_tool_name'), 'mcp_tool_registrations', ['tool_name'], unique=False)

    # 创建 mcp_tool_call_logs 表
    op.create_table(
        'mcp_tool_call_logs',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('server_id', sa.Integer(), nullable=False, comment='Server ID'),
        sa.Column('tool_id', sa.Integer(), nullable=True, comment='工具 ID'),
        sa.Column('tool_name', sa.String(length=200), nullable=False, comment='工具名称'),
        sa.Column('parameters', postgresql.JSON(), nullable=True, comment='调用参数'),
        sa.Column('result', postgresql.JSON(), nullable=True, comment='调用结果'),
        sa.Column('error_message', sa.Text(), nullable=True, comment='错误信息'),
        sa.Column('status', sa.String(length=20), nullable=False, comment='状态：success/error/timeout'),
        sa.Column('latency_ms', sa.Integer(), nullable=False, comment='延迟（毫秒）'),
        sa.Column('trace_id', sa.String(length=100), nullable=True, comment='追踪 ID'),
        sa.Column('created_at', sa.DateTime(), server_default=sa.text('now()'), nullable=False, comment='创建时间'),
        sa.ForeignKeyConstraint(['server_id'], ['mcp_server_configs.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['tool_id'], ['mcp_tool_registrations.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id'),
        comment='MCP 工具调用日志表'
    )
    op.create_index(op.f('ix_mcp_tool_call_logs_id'), 'mcp_tool_call_logs', ['id'], unique=False)
    op.create_index(op.f('ix_mcp_tool_call_logs_server_id'), 'mcp_tool_call_logs', ['server_id'], unique=False)
    op.create_index(op.f('ix_mcp_tool_call_logs_tool_id'), 'mcp_tool_call_logs', ['tool_id'], unique=False)
    op.create_index(op.f('ix_mcp_tool_call_logs_created_at'), 'mcp_tool_call_logs', ['created_at'], unique=False)


def downgrade():
    # 删除 mcp_tool_call_logs 表
    op.drop_index(op.f('ix_mcp_tool_call_logs_created_at'), table_name='mcp_tool_call_logs')
    op.drop_index(op.f('ix_mcp_tool_call_logs_tool_id'), table_name='mcp_tool_call_logs')
    op.drop_index(op.f('ix_mcp_tool_call_logs_server_id'), table_name='mcp_tool_call_logs')
    op.drop_index(op.f('ix_mcp_tool_call_logs_id'), table_name='mcp_tool_call_logs')
    op.drop_table('mcp_tool_call_logs')

    # 删除 mcp_tool_registrations 表
    op.drop_index(op.f('ix_mcp_tool_registrations_tool_name'), table_name='mcp_tool_registrations')
    op.drop_index(op.f('ix_mcp_tool_registrations_server_id'), table_name='mcp_tool_registrations')
    op.drop_index(op.f('ix_mcp_tool_registrations_id'), table_name='mcp_tool_registrations')
    op.drop_table('mcp_tool_registrations')

    # 删除 mcp_server_configs 表
    op.drop_index(op.f('ix_mcp_server_configs_name'), table_name='mcp_server_configs')
    op.drop_index(op.f('ix_mcp_server_configs_id'), table_name='mcp_server_configs')
    op.drop_table('mcp_server_configs')
