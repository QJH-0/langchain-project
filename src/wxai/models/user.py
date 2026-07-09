"""用户模型"""

from datetime import datetime
from typing import Optional, TYPE_CHECKING

from sqlalchemy import String, Boolean, DateTime, Integer, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from wxai.db.session import Base

if TYPE_CHECKING:
    from wxai.models.content import Blog


class User(Base):
    """用户表"""

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    username: Mapped[str] = mapped_column(String(100), unique=True, nullable=False, comment="用户名")
    email: Mapped[Optional[str]] = mapped_column(String(200), unique=True, comment="邮箱")
    hashed_password: Mapped[Optional[str]] = mapped_column(String(200), comment="密码哈希")
    full_name: Mapped[Optional[str]] = mapped_column(String(200), comment="全名")

    # 个人信息
    avatar_url: Mapped[Optional[str]] = mapped_column(String(500), comment="头像 URL")
    bio: Mapped[Optional[str]] = mapped_column(Text, comment="个人简介")
    daily_ai_quota: Mapped[int] = mapped_column(Integer, default=50, comment="每日 AI 调用额度")

    # 状态
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, comment="是否启用")
    is_superuser: Mapped[bool] = mapped_column(Boolean, default=False, comment="是否超级管理员")

    # 角色
    role: Mapped[str] = mapped_column(String(50), default="user", comment="角色: admin/editor/user")

    # 时间戳
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now(), comment="创建时间")
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=func.now(), onupdate=func.now(), comment="更新时间"
    )
    last_login_at: Mapped[Optional[datetime]] = mapped_column(DateTime, comment="最后登录时间")

    # 关系
    blogs: Mapped[list["Blog"]] = relationship("Blog", back_populates="author")
