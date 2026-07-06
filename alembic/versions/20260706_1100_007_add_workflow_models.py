"""添加工作流编排相关模型

Revision ID: 20260706_1100_007
Revises: 20260706_1000_006
Create Date: 2026-07-06 11:00:00

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '20260706_1100_007'
down_revision: Union[str, None] = '20260706_1000_006'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 创建 workflows 表
    op.create_table(
        'workflows',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('name', sa.String(length=200), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('workflow_type', sa.String(length=50), nullable=False),
        sa.Column('definition', postgresql.JSON(), nullable=False),
        sa.Column('config', postgresql.JSON(), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=False),
        sa.Column('is_template', sa.Boolean(), nullable=False),
        sa.Column('total_executions', sa.Integer(), nullable=False),
        sa.Column('success_executions', sa.Integer(), nullable=False),
        sa.Column('failure_executions', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        comment='工作流定义表'
    )
    op.create_index(op.f('ix_workflow_type'), 'workflows', ['workflow_type'], unique=False)
    op.create_index(op.f('ix_workflow_active'), 'workflows', ['is_active'], unique=False)
    op.create_index(op.f('ix_workflow_template'), 'workflows', ['is_template'], unique=False)

    # 创建 workflow_executions 表
    op.create_table(
        'workflow_executions',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('workflow_id', sa.Integer(), nullable=False),
        sa.Column('thread_id', sa.String(length=100), nullable=False),
        sa.Column('run_id', sa.String(length=100), nullable=True),
        sa.Column('trigger_type', sa.String(length=50), nullable=False),
        sa.Column('trigger_user_id', sa.String(length=36), nullable=True),
        sa.Column('trigger_data', postgresql.JSON(), nullable=True),
        sa.Column('input_data', postgresql.JSON(), nullable=True),
        sa.Column('status', sa.String(length=20), nullable=False),
        sa.Column('output_data', postgresql.JSON(), nullable=True),
        sa.Column('error_message', sa.Text(), nullable=True),
        sa.Column('error_stack', sa.Text(), nullable=True),
        sa.Column('started_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('completed_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('duration_seconds', sa.Float(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['workflow_id'], ['workflows.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        comment='工作流执行记录表'
    )
    op.create_index(op.f('ix_workflow_execution_thread_id'), 'workflow_executions', ['thread_id'], unique=True)
    op.create_index(op.f('ix_workflow_execution_status'), 'workflow_executions', ['status'], unique=False)
    op.create_index(op.f('ix_workflow_execution_created_at'), 'workflow_executions', ['created_at'], unique=False)

    # 创建 workflow_node_executions 表
    op.create_table(
        'workflow_node_executions',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('execution_id', sa.Integer(), nullable=False),
        sa.Column('node_name', sa.String(length=200), nullable=False),
        sa.Column('node_type', sa.String(length=50), nullable=False),
        sa.Column('status', sa.String(length=20), nullable=False),
        sa.Column('retry_count', sa.Integer(), nullable=False),
        sa.Column('max_retries', sa.Integer(), nullable=False),
        sa.Column('input_data', postgresql.JSON(), nullable=True),
        sa.Column('output_data', postgresql.JSON(), nullable=True),
        sa.Column('error_message', sa.Text(), nullable=True),
        sa.Column('started_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('completed_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('duration_seconds', sa.Float(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['execution_id'], ['workflow_executions.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        comment='工作流节点执行记录表'
    )
    op.create_index(op.f('ix_workflow_node_execution_execution_id'), 'workflow_node_executions', ['execution_id'], unique=False)
    op.create_index(op.f('ix_workflow_node_execution_node_name'), 'workflow_node_executions', ['node_name'], unique=False)
    op.create_index(op.f('ix_workflow_node_execution_status'), 'workflow_node_executions', ['status'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_workflow_node_execution_status'), table_name='workflow_node_executions')
    op.drop_index(op.f('ix_workflow_node_execution_node_name'), table_name='workflow_node_executions')
    op.drop_index(op.f('ix_workflow_node_execution_execution_id'), table_name='workflow_node_executions')
    op.drop_table('workflow_node_executions')
    
    op.drop_index(op.f('ix_workflow_execution_created_at'), table_name='workflow_executions')
    op.drop_index(op.f('ix_workflow_execution_status'), table_name='workflow_executions')
    op.drop_index(op.f('ix_workflow_execution_thread_id'), table_name='workflow_executions')
    op.drop_table('workflow_executions')
    
    op.drop_index(op.f('ix_workflow_template'), table_name='workflows')
    op.drop_index(op.f('ix_workflow_active'), table_name='workflows')
    op.drop_index(op.f('ix_workflow_type'), table_name='workflows')
    op.drop_table('workflows')
