"""add comment model

Revision ID: 004
Revises: 003
Create Date: 2026-07-03 18:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '004'
down_revision: Union[str, None] = '003'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Create comments table
    op.create_table(
        'comments',
        sa.Column('id', sa.String(36), primary_key=True),
        sa.Column('content', sa.Text(), nullable=False),
        sa.Column('blog_id', sa.String(36), nullable=False),
        sa.Column('author_id', sa.String(36), nullable=False),
        sa.Column('parent_id', sa.String(36), nullable=True),
        sa.Column('is_approved', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('like_count', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('now()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('now()')),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.Index('ix_comments_blog_id', 'blog_id'),
        sa.Index('ix_comments_author_id', 'author_id'),
        sa.Index('ix_comments_parent_id', 'parent_id'),
    )

    # Add access_level and is_public columns to files table
    op.add_column('files', sa.Column('is_public', sa.Boolean(), nullable=False, server_default='false'))
    op.add_column('files', sa.Column('access_level', sa.String(20), nullable=False, server_default='private'))


def downgrade() -> None:
    # Drop comments table
    op.drop_table('comments')

    # Remove added columns from files table
    op.drop_column('files', 'access_level')
    op.drop_column('files', 'is_public')
