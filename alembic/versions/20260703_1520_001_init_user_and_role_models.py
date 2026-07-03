"""init user and role models

Revision ID: 001
Revises: 
Create Date: 2026-07-03 15:20:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '001'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Create roles table
    op.create_table(
        'roles',
        sa.Column('id', sa.String(36), primary_key=True),
        sa.Column('name', sa.String(50), nullable=False, unique=True),
        sa.Column('code', sa.String(50), nullable=False, unique=True),
        sa.Column('description', sa.String(255), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default='true'),
        # Base model fields
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_by', sa.String(100), nullable=True),
        sa.Column('updated_by', sa.String(100), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('now()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('now()')),
        sa.Index('ix_roles_code', 'code'),
        sa.Index('ix_roles_name', 'name'),
        sa.Index('ix_roles_is_deleted', 'is_deleted'),
    )

    # Create permissions table
    op.create_table(
        'permissions',
        sa.Column('id', sa.String(36), primary_key=True),
        sa.Column('name', sa.String(100), nullable=False, unique=True),
        sa.Column('code', sa.String(100), nullable=False, unique=True),
        sa.Column('resource', sa.String(50), nullable=False),
        sa.Column('action', sa.String(50), nullable=False),
        sa.Column('description', sa.String(255), nullable=True),
        # Base model fields
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_by', sa.String(100), nullable=True),
        sa.Column('updated_by', sa.String(100), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('now()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('now()')),
        sa.Index('ix_permissions_code', 'code'),
        sa.Index('ix_permissions_name', 'name'),
        sa.Index('ix_permissions_resource', 'resource'),
        sa.Index('ix_permissions_is_deleted', 'is_deleted'),
    )

    # Create users table
    op.create_table(
        'users',
        sa.Column('id', sa.String(36), primary_key=True),
        sa.Column('username', sa.String(50), nullable=False, unique=True),
        sa.Column('email', sa.String(100), nullable=False, unique=True),
        sa.Column('password_hash', sa.String(255), nullable=False),
        sa.Column('full_name', sa.String(100), nullable=True),
        sa.Column('avatar_url', sa.String(500), nullable=True),
        sa.Column('bio', sa.Text(), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('is_superuser', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('is_verified', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('failed_login_attempts', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('locked_until', sa.DateTime(timezone=True), nullable=True),
        sa.Column('last_login_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('last_login_ip', sa.String(50), nullable=True),
        # Base model fields
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_by', sa.String(100), nullable=True),
        sa.Column('updated_by', sa.String(100), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('now()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('now()')),
        sa.Index('ix_users_email', 'email'),
        sa.Index('ix_users_username', 'username'),
        sa.Index('ix_users_is_deleted', 'is_deleted'),
    )

    # Create role_permissions association table
    op.create_table(
        'role_permissions',
        sa.Column('role_id', sa.String(36), nullable=False),
        sa.Column('permission_id', sa.String(36), nullable=False),
        sa.ForeignKeyConstraint(['role_id'], ['roles.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['permission_id'], ['permissions.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('role_id', 'permission_id'),
    )

    # Create user_roles association table
    op.create_table(
        'user_roles',
        sa.Column('user_id', sa.String(36), nullable=False),
        sa.Column('role_id', sa.String(36), nullable=False),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['role_id'], ['roles.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('user_id', 'role_id'),
    )

    # Insert default roles
    op.execute("""
        INSERT INTO roles (id, name, code, description, is_active)
        VALUES 
            ('550e8400-e29b-41d4-a716-446655440001', 'Super User', 'superuser', 'Super user with all permissions', true),
            ('550e8400-e29b-41d4-a716-446655440002', 'Admin', 'admin', 'Administrator with management permissions', true),
            ('550e8400-e29b-41d4-a716-446655440003', 'User', 'user', 'Regular user with basic permissions', true)
    """)

    # Insert default permissions
    op.execute("""
        INSERT INTO permissions (id, name, code, resource, action, description)
        VALUES 
            ('550e8400-e29b-41d4-a716-446655440101', 'Create User', 'user:create', 'user', 'create', 'Create new users'),
            ('550e8400-e29b-41d4-a716-446655440102', 'Read User', 'user:read', 'user', 'read', 'Read user information'),
            ('550e8400-e29b-41d4-a716-446655440103', 'Update User', 'user:update', 'user', 'update', 'Update user information'),
            ('550e8400-e29b-41d4-a716-446655440104', 'Delete User', 'user:delete', 'user', 'delete', 'Delete users'),
            ('550e8400-e29b-41d4-a716-446655440201', 'Create Role', 'role:create', 'role', 'create', 'Create new roles'),
            ('550e8400-e29b-41d4-a716-446655440202', 'Read Role', 'role:read', 'role', 'read', 'Read role information'),
            ('550e8400-e29b-41d4-a716-446655440203', 'Update Role', 'role:update', 'role', 'update', 'Update role information'),
            ('550e8400-e29b-41d4-a716-446655440204', 'Delete Role', 'role:delete', 'role', 'delete', 'Delete roles'),
            ('550e8400-e29b-41d4-a716-446655440301', 'Create Blog', 'blog:create', 'blog', 'create', 'Create new blog posts'),
            ('550e8400-e29b-41d4-a716-446655440302', 'Read Blog', 'blog:read', 'blog', 'read', 'Read blog posts'),
            ('550e8400-e29b-41d4-a716-446655440303', 'Update Blog', 'blog:update', 'blog', 'update', 'Update blog posts'),
            ('550e8400-e29b-41d4-a716-446655440304', 'Delete Blog', 'blog:delete', 'blog', 'delete', 'Delete blog posts'),
            ('550e8400-e29b-41d4-a716-446655440401', 'Publish WeChat', 'wechat:publish', 'wechat', 'publish', 'Publish to WeChat Official Account')
    """)

    # Assign all permissions to superuser role
    op.execute("""
        INSERT INTO role_permissions (role_id, permission_id)
        SELECT '550e8400-e29b-41d4-a716-446655440001', id FROM permissions
    """)

    # Assign basic permissions to user role
    op.execute("""
        INSERT INTO role_permissions (role_id, permission_id)
        SELECT '550e8400-e29b-41d4-a716-446655440003', id FROM permissions 
        WHERE code IN ('blog:read', 'blog:create', 'blog:update', 'blog:delete')
    """)


def downgrade() -> None:
    # Drop tables in reverse order
    op.drop_table('user_roles')
    op.drop_table('role_permissions')
    op.drop_table('users')
    op.drop_table('permissions')
    op.drop_table('roles')
