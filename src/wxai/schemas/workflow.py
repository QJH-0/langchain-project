"""工作流相关 Schema"""

from datetime import datetime
from typing import Optional, Any, Literal
from pydantic import BaseModel, Field, field_validator
from uuid import UUID


class WorkflowBase(BaseModel):
    """工作流基础模型"""
    
    name: str = Field(..., description="工作流名称", max_length=200)
    description: Optional[str] = Field(None, description="工作流描述")
    workflow_type: Literal["news_processing", "blog_publishing", "custom"] = Field(
        ..., description="工作流类型"
    )
    definition: dict = Field(..., description="工作流定义（节点和边）")
    config: Optional[dict] = Field(None, description="工作流配置")
    is_active: bool = Field(True, description="是否启用")
    is_template: bool = Field(False, description="是否为模板")


class WorkflowCreate(WorkflowBase):
    """创建工作流请求"""
    pass


class WorkflowUpdate(BaseModel):
    """更新工作流请求"""
    
    name: Optional[str] = Field(None, max_length=200)
    description: Optional[str] = None
    definition: Optional[dict] = None
    config: Optional[dict] = None
    is_active: Optional[bool] = None
    is_template: Optional[bool] = None


class WorkflowResponse(WorkflowBase):
    """工作流响应"""
    
    id: int
    total_executions: int = 0
    success_executions: int = 0
    failure_executions: int = 0
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class WorkflowListResponse(BaseModel):
    """工作流列表响应"""
    
    items: list[WorkflowResponse]
    total: int
    page: int
    page_size: int


class WorkflowExecutionBase(BaseModel):
    """工作流执行基础模型"""
    
    workflow_id: int = Field(..., description="工作流ID")
    trigger_type: Literal["manual", "scheduled", "webhook"] = Field(
        "manual", description="触发类型"
    )
    trigger_user_id: Optional[str] = Field(None, description="触发用户ID")
    trigger_data: Optional[dict] = Field(None, description="触发数据")
    input_data: Optional[dict] = Field(None, description="输入数据")


class WorkflowExecutionCreate(WorkflowExecutionBase):
    """创建工作流执行请求"""
    pass


class WorkflowExecutionResponse(WorkflowExecutionBase):
    """工作流执行响应"""
    
    id: int
    thread_id: str
    run_id: Optional[str]
    status: Literal["pending", "running", "completed", "failed", "cancelled"]
    output_data: Optional[dict]
    error_message: Optional[str]
    error_stack: Optional[str]
    started_at: Optional[datetime]
    completed_at: Optional[datetime]
    duration_seconds: Optional[float]
    created_at: datetime
    updated_at: datetime
    
    # 关联的工作流信息
    workflow: Optional[WorkflowResponse] = None

    class Config:
        from_attributes = True


class WorkflowExecutionListResponse(BaseModel):
    """工作流执行列表响应"""
    
    items: list[WorkflowExecutionResponse]
    total: int
    page: int
    page_size: int


class WorkflowNodeExecutionResponse(BaseModel):
    """工作流节点执行响应"""
    
    id: int
    execution_id: int
    node_name: str
    node_type: str
    status: Literal["pending", "running", "completed", "failed", "skipped"]
    retry_count: int
    max_retries: int
    input_data: Optional[dict]
    output_data: Optional[dict]
    error_message: Optional[str]
    started_at: Optional[datetime]
    completed_at: Optional[datetime]
    duration_seconds: Optional[float]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class WorkflowTriggerRequest(BaseModel):
    """触发工作流请求"""
    
    workflow_id: int = Field(..., description="工作流ID")
    trigger_data: Optional[dict] = Field(None, description="触发数据")
    input_data: Optional[dict] = Field(None, description="输入数据")
    async_execution: bool = Field(True, description="是否异步执行")


class WorkflowControlRequest(BaseModel):
    """工作流控制请求"""
    
    action: Literal["pause", "resume", "cancel"] = Field(..., description="控制动作")
    reason: Optional[str] = Field(None, description="操作原因")


class WorkflowStatusResponse(BaseModel):
    """工作流状态响应"""
    
    thread_id: str
    status: Literal["pending", "running", "completed", "failed", "cancelled"]
    current_node: Optional[str] = None
    completed_nodes: list[str] = []
    failed_nodes: list[str] = []
    progress: float = Field(0.0, ge=0.0, le=1.0, description="进度（0-1）")
    started_at: Optional[datetime] = None
    estimated_completion: Optional[datetime] = None


class WorkflowVisualizationRequest(BaseModel):
    """工作流可视化请求"""
    
    workflow_id: int = Field(..., description="工作流ID")
    format: Literal["mermaid", "dot"] = Field("mermaid", description="输出格式")
    include_execution: bool = Field(False, description="是否包含执行状态")
    execution_id: Optional[int] = Field(None, description="执行ID（当include_execution为True时）")


class WorkflowVisualizationResponse(BaseModel):
    """工作流可视化响应"""
    
    format: str
    content: str
    metadata: Optional[dict] = None


class WorkflowTemplateCreate(BaseModel):
    """创建工作流模板请求"""
    
    name: str = Field(..., description="模板名称", max_length=200)
    description: Optional[str] = Field(None, description="模板描述")
    workflow_type: Literal["news_processing", "blog_publishing", "custom"] = Field(
        ..., description="工作流类型"
    )
    definition: dict = Field(..., description="工作流定义")
    config: Optional[dict] = Field(None, description="默认配置")


class WorkflowTemplateResponse(WorkflowResponse):
    """工作流模板响应"""
    pass


class WorkflowHistoryRequest(BaseModel):
    """工作流历史查询请求"""
    
    workflow_id: int = Field(..., description="工作流ID")
    page: int = Field(1, ge=1, description="页码")
    page_size: int = Field(20, ge=1, le=100, description="每页数量")
    status: Optional[Literal["pending", "running", "completed", "failed", "cancelled"]] = None
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
