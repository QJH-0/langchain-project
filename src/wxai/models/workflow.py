"""工作流编排相关模型"""

from datetime import datetime
from typing import Optional
from sqlalchemy import String, Text, Integer, Float, Boolean, DateTime, JSON, ForeignKey, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from src.wxai.db.session import Base


class Workflow(Base):
    """工作流定义表"""

    __tablename__ = "workflows"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False, comment="工作流名称")
    description: Mapped[Optional[str]] = mapped_column(Text, comment="工作流描述")
    workflow_type: Mapped[str] = mapped_column(
        String(50), nullable=False, comment="工作流类型：news_processing/blog_publishing/custom"
    )
    
    # 工作流定义（JSON格式）
    definition: Mapped[dict] = mapped_column(JSON, nullable=False, comment="工作流定义（节点和边）")
    
    # 配置
    config: Mapped[Optional[dict]] = mapped_column(JSON, comment="工作流配置")
    
    # 状态
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, comment="是否启用")
    is_template: Mapped[bool] = mapped_column(Boolean, default=False, comment="是否为模板")
    
    # 统计
    total_executions: Mapped[int] = mapped_column(Integer, default=0, comment="总执行次数")
    success_executions: Mapped[int] = mapped_column(Integer, default=0, comment="成功执行次数")
    failure_executions: Mapped[int] = mapped_column(Integer, default=0, comment="失败执行次数")
    
    # 时间戳
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now(), comment="创建时间")
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=func.now(), onupdate=func.now(), comment="更新时间"
    )

    # 关系
    executions: Mapped[list["WorkflowExecution"]] = relationship(
        "WorkflowExecution", back_populates="workflow", cascade="all, delete-orphan"
    )

    __table_args__ = (
        Index("idx_workflow_type", "workflow_type"),
        Index("idx_workflow_active", "is_active"),
        Index("idx_workflow_template", "is_template"),
    )


class WorkflowExecution(Base):
    """工作流执行记录表"""

    __tablename__ = "workflow_executions"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    workflow_id: Mapped[int] = mapped_column(
        ForeignKey("workflows.id", ondelete="CASCADE"), nullable=False, comment="工作流ID"
    )
    
    # 执行信息
    thread_id: Mapped[str] = mapped_column(String(100), nullable=False, comment="LangGraph线程ID")
    run_id: Mapped[Optional[str]] = mapped_column(String(100), comment="运行ID")
    
    # 触发信息
    trigger_type: Mapped[str] = mapped_column(
        String(50), default="manual", comment="触发类型：manual/scheduled/webhook"
    )
    trigger_user_id: Mapped[Optional[str]] = mapped_column(String(36), comment="触发用户ID")
    trigger_data: Mapped[Optional[dict]] = mapped_column(JSON, comment="触发数据")
    
    # 状态
    status: Mapped[str] = mapped_column(
        String(20), default="pending", comment="状态：pending/running/completed/failed/cancelled"
    )
    
    # 输入输出
    input_data: Mapped[Optional[dict]] = mapped_column(JSON, comment="输入数据")
    output_data: Mapped[Optional[dict]] = mapped_column(JSON, comment="输出数据")
    
    # 错误信息
    error_message: Mapped[Optional[str]] = mapped_column(Text, comment="错误信息")
    error_stack: Mapped[Optional[str]] = mapped_column(Text, comment="错误堆栈")
    
    # 时间统计
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime, comment="开始时间")
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime, comment="完成时间")
    duration_seconds: Mapped[Optional[float]] = mapped_column(Float, comment="执行时长（秒）")
    
    # 时间戳
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now(), comment="创建时间")
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=func.now(), onupdate=func.now(), comment="更新时间"
    )

    # 关系
    workflow: Mapped["Workflow"] = relationship("Workflow", back_populates="executions")
    nodes: Mapped[list["WorkflowNodeExecution"]] = relationship(
        "WorkflowNodeExecution", back_populates="execution", cascade="all, delete-orphan"
    )

    __table_args__ = (
        Index("idx_workflow_execution_thread_id", "thread_id", unique=True),
        Index("idx_workflow_execution_status", "status"),
        Index("idx_workflow_execution_created_at", "created_at"),
    )


class WorkflowNodeExecution(Base):
    """工作流节点执行记录表"""

    __tablename__ = "workflow_node_executions"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    execution_id: Mapped[int] = mapped_column(
        ForeignKey("workflow_executions.id", ondelete="CASCADE"), nullable=False, comment="执行ID"
    )
    
    # 节点信息
    node_name: Mapped[str] = mapped_column(String(200), nullable=False, comment="节点名称")
    node_type: Mapped[str] = mapped_column(String(50), nullable=False, comment="节点类型")
    
    # 状态
    status: Mapped[str] = mapped_column(
        String(20), default="pending", comment="状态：pending/running/completed/failed/skipped"
    )
    
    # 重试信息
    retry_count: Mapped[int] = mapped_column(Integer, default=0, comment="重试次数")
    max_retries: Mapped[int] = mapped_column(Integer, default=3, comment="最大重试次数")
    
    # 输入输出
    input_data: Mapped[Optional[dict]] = mapped_column(JSON, comment="节点输入")
    output_data: Mapped[Optional[dict]] = mapped_column(JSON, comment="节点输出")
    
    # 错误信息
    error_message: Mapped[Optional[str]] = mapped_column(Text, comment="错误信息")
    
    # 时间统计
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime, comment="开始时间")
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime, comment="完成时间")
    duration_seconds: Mapped[Optional[float]] = mapped_column(Float, comment="执行时长（秒）")
    
    # 时间戳
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now(), comment="创建时间")
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=func.now(), onupdate=func.now(), comment="更新时间"
    )

    # 关系
    execution: Mapped["WorkflowExecution"] = relationship("WorkflowExecution", back_populates="nodes")

    __table_args__ = (
        Index("idx_workflow_node_execution_execution_id", "execution_id"),
        Index("idx_workflow_node_execution_node_name", "node_name"),
        Index("idx_workflow_node_execution_status", "status"),
    )
