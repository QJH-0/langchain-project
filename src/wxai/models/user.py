"""用户模型

注意：当前为最小实现，仅提供 User 模型基本结构。
完整认证系统将在后续集成时完善。
"""

from datetime import datetime
from typing import Optional

from sqlalchemy import String, Boolean, DateTime, Integer
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql import func

from wxai.db.session import Base


class User(Base):
    """用户表"""

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    username: Mapped[str] = mapped_column(String(100), unique=True, nullable=False, comment="用户名")
    email: Mapped[Optional[str]] = mapped_column(String(200), unique=True, comment="邮箱")
    hashed_password: Mapped[Optional[str]] = mapped_column(String(200), comment="密码哈希")
    full_name: Mapped[Optional[str]] = mapped_column(String(200), comment="全名")

    # 状态
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, comment="是否启用")
    is_superuser: Mapped[bool] = mapped_column(Boolean, default=False, comment="是否超级管理员")

    # 角色
    role: Mapped[str] = mapped_column(String(50), default="user", comment="角色")

    # 时间戳
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now(), comment="创建时间")
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=func.now(), onupdate=func.now(), comment="更新时间"
    )
    last_login_at: Mapped[Optional[datetime]] = mapped_column(DateTime, comment="最后登录时间")
