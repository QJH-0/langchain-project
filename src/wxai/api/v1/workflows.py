"""工作流 API 路由"""

import logging
from datetime import datetime
from typing import Optional
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, or_, desc, func

from wxai.api.v1.auth import get_current_user
from wxai.core.deps import get_db
from wxai.models.user import User
from wxai.models.workflow import Workflow, WorkflowExecution, WorkflowNodeExecution
from wxai.schemas.workflow import (
    WorkflowCreate,
    WorkflowUpdate,
    WorkflowResponse,
    WorkflowListResponse,
    WorkflowExecutionCreate,
    WorkflowExecutionResponse,
    WorkflowExecutionListResponse,
    WorkflowNodeExecutionResponse,
    WorkflowTriggerRequest,
    WorkflowControlRequest,
    WorkflowStatusResponse,
    WorkflowVisualizationRequest,
    WorkflowVisualizationResponse,
    WorkflowTemplateCreate,
    WorkflowTemplateResponse,
    WorkflowHistoryRequest,
)
from wxai.services.workflow_engine import workflow_engine

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/workflows", tags=["workflows"])


# ==================== 工作流管理 ====================

@router.post("", response_model=WorkflowResponse, status_code=status.HTTP_201_CREATED)
async def create_workflow(
    workflow_data: WorkflowCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """创建工作流"""
    
    # 检查同名工作流
    result = await db.execute(
        select(Workflow).where(Workflow.name == workflow_data.name)
    )
    if result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Workflow with this name already exists"
        )
    
    # 创建工作流
    workflow = Workflow(**workflow_data.model_dump())
    db.add(workflow)
    await db.commit()
    await db.refresh(workflow)
    
    logger.info(f"Workflow created: {workflow.id} - {workflow.name}")
    return workflow


@router.get("", response_model=WorkflowListResponse)
async def list_workflows(
    page: int = 1,
    page_size: int = 20,
    workflow_type: Optional[str] = None,
    is_active: Optional[bool] = None,
    is_template: Optional[bool] = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """获取工作流列表"""
    
    # 构建查询
    conditions = []
    if workflow_type:
        conditions.append(Workflow.workflow_type == workflow_type)
    if is_active is not None:
        conditions.append(Workflow.is_active == is_active)
    if is_template is not None:
        conditions.append(Workflow.is_template == is_template)
    
    query = select(Workflow)
    if conditions:
        query = query.where(and_(*conditions))
    
    # 分页
    query = query.order_by(desc(Workflow.created_at))
    result = await db.execute(query.offset((page - 1) * page_size).limit(page_size))
    workflows = result.scalars().all()
    
    # 获取总数
    count_query = select(func.count()).select_from(Workflow)
    if conditions:
        count_query = count_query.where(and_(*conditions))
    total_result = await db.execute(count_query)
    total = total_result.scalar()
    
    return WorkflowListResponse(
        items=workflows,
        total=total,
        page=page,
        page_size=page_size
    )


@router.get("/{workflow_id:int}", response_model=WorkflowResponse)
async def get_workflow(
    workflow_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """获取工作流详情"""
    
    result = await db.execute(select(Workflow).where(Workflow.id == workflow_id))
    workflow = result.scalar_one_or_none()
    
    if not workflow:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Workflow not found"
        )
    
    return workflow


@router.put("/{workflow_id:int}", response_model=WorkflowResponse)
async def update_workflow(
    workflow_id: int,
    workflow_data: WorkflowUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """更新工作流"""
    
    result = await db.execute(select(Workflow).where(Workflow.id == workflow_id))
    workflow = result.scalar_one_or_none()
    
    if not workflow:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Workflow not found"
        )
    
    # 更新字段
    update_data = workflow_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(workflow, field, value)
    
    await db.commit()
    await db.refresh(workflow)
    
    logger.info(f"Workflow updated: {workflow_id}")
    return workflow


@router.delete("/{workflow_id:int}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_workflow(
    workflow_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """删除工作流"""
    
    result = await db.execute(select(Workflow).where(Workflow.id == workflow_id))
    workflow = result.scalar_one_or_none()
    
    if not workflow:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Workflow not found"
        )
    
    await db.delete(workflow)
    await db.commit()
    
    logger.info(f"Workflow deleted: {workflow_id}")


# ==================== 工作流执行 ====================

@router.post("/trigger", response_model=WorkflowExecutionResponse)
async def trigger_workflow(
    request: WorkflowTriggerRequest,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """触发工作流执行"""
    
    # 获取工作流
    result = await db.execute(select(Workflow).where(Workflow.id == request.workflow_id))
    workflow = result.scalar_one_or_none()
    
    if not workflow:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Workflow not found"
        )
    
    if not workflow.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Workflow is not active"
        )
    
    # 创建执行记录
    execution = WorkflowExecution(
        workflow_id=request.workflow_id,
        thread_id=str(uuid4()),
        trigger_type="manual",
        trigger_user_id=str(current_user.id) if current_user else None,
        trigger_data=request.trigger_data,
        input_data=request.input_data,
        status="pending"
    )
    db.add(execution)
    await db.commit()
    await db.refresh(execution)
    
    # 异步执行工作流
    if request.async_execution:
        background_tasks.add_task(
            _execute_workflow_async,
            execution.id,
            execution.thread_id,
            workflow.workflow_type,
            request.input_data or {}
        )
    else:
        # 同步执行
        await _execute_workflow_async(
            execution.id,
            execution.thread_id,
            workflow.workflow_type,
            request.input_data or {}
        )
        await db.refresh(execution)
    
    # 更新工作流统计
    workflow.total_executions += 1
    await db.commit()
    
    logger.info(f"Workflow triggered: {execution.id} - {workflow.name}")
    return execution


async def _execute_workflow_async(
    execution_id: int,
    thread_id: str,
    workflow_type: str,
    input_data: dict
):
    """异步执行工作流
    
    注意：此函数创建独立的数据库会话，不依赖请求上下文的会话。
    适用于 BackgroundTasks 场景（请求结束后 db session 已关闭）。
    """
    from wxai.db.session import async_session
    
    async with async_session() as db:
        try:
            # 更新状态为运行中
            result = await db.execute(
                select(WorkflowExecution).where(WorkflowExecution.id == execution_id)
            )
            execution = result.scalar_one_or_none()
            
            if execution:
                execution.status = "running"
                execution.started_at = datetime.now()
                await db.commit()
            
            # 执行工作流
            result = await workflow_engine.trigger_workflow(
                workflow_type=workflow_type,
                input_data=input_data,
                thread_id=thread_id,
                execution_id=execution_id
            )
            
            # 更新执行结果
            if execution:
                execution.status = result.get("status", "failed")
                execution.output_data = result.get("output_data")
                execution.completed_at = datetime.now()
                
                if execution.started_at:
                    duration = (execution.completed_at - execution.started_at).total_seconds()
                    execution.duration_seconds = duration
                
                if result.get("status") == "failed":
                    execution.error_message = result.get("error")
                    execution.error_stack = str(result.get("errors", []))
                
                await db.commit()
                
                # 更新工作流统计
                workflow_result = await db.execute(
                    select(Workflow).where(Workflow.id == execution.workflow_id)
                )
                workflow = workflow_result.scalar_one_or_none()
                
                if workflow:
                    if result.get("status") == "completed":
                        workflow.success_executions += 1
                    else:
                        workflow.failure_executions += 1
                    await db.commit()
        
        except Exception as e:
            logger.error(f"Workflow execution failed: {e}")
            
            # 更新为失败状态
            result = await db.execute(
                select(WorkflowExecution).where(WorkflowExecution.id == execution_id)
            )
            execution = result.scalar_one_or_none()
            
            if execution:
                execution.status = "failed"
                execution.error_message = str(e)
                execution.completed_at = datetime.now()
                await db.commit()


@router.get("/executions/{execution_id}", response_model=WorkflowExecutionResponse)
async def get_execution(
    execution_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """获取执行详情"""
    
    result = await db.execute(
        select(WorkflowExecution).where(WorkflowExecution.id == execution_id)
    )
    execution = result.scalar_one_or_none()
    
    if not execution:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Execution not found"
        )
    
    # 加载关联的工作流信息
    workflow_result = await db.execute(
        select(Workflow).where(Workflow.id == execution.workflow_id)
    )
    execution.workflow = workflow_result.scalar_one_or_none()
    
    return execution


@router.get("/executions", response_model=WorkflowExecutionListResponse)
async def list_executions(
    workflow_id: Optional[int] = None,
    status: Optional[str] = None,
    page: int = 1,
    page_size: int = 20,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """获取执行列表"""
    
    # 构建查询
    conditions = []
    if workflow_id:
        conditions.append(WorkflowExecution.workflow_id == workflow_id)
    if status:
        conditions.append(WorkflowExecution.status == status)
    
    query = select(WorkflowExecution)
    if conditions:
        query = query.where(and_(*conditions))
    
    # 分页
    query = query.order_by(desc(WorkflowExecution.created_at))
    result = await db.execute(query.offset((page - 1) * page_size).limit(page_size))
    executions = result.scalars().all()
    
    # 获取总数
    count_query = select(func.count()).select_from(WorkflowExecution)
    if conditions:
        count_query = count_query.where(and_(*conditions))
    total_result = await db.execute(count_query)
    total = total_result.scalar()
    
    return WorkflowExecutionListResponse(
        items=executions,
        total=total,
        page=page,
        page_size=page_size
    )


@router.post("/executions/{execution_id}/control", response_model=WorkflowExecutionResponse)
async def control_execution(
    execution_id: int,
    request: WorkflowControlRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """控制工作流执行（暂停/恢复/取消）"""
    
    result = await db.execute(
        select(WorkflowExecution).where(WorkflowExecution.id == execution_id)
    )
    execution = result.scalar_one_or_none()
    
    if not execution:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Execution not found"
        )
    
    if execution.status not in ["pending", "running"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Execution cannot be controlled in current state"
        )
    
    # 执行控制操作
    if request.action == "pause":
        execution.status = "cancelled"  # LangGraph 暂不支持暂停，用取消代替
    elif request.action == "resume":
        # 恢复执行（用于人工审核后）
        if execution.status != "cancelled":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Execution cannot be resumed"
            )
        
        # 恢复工作流
        result = await workflow_engine.resume_workflow(
            thread_id=execution.thread_id,
            resume_data={"approved": True}
        )
        
        execution.status = result.get("status", "failed")
        execution.output_data = result.get("output_data")
        if result.get("status") == "completed":
            execution.completed_at = datetime.now()
    
    elif request.action == "cancel":
        execution.status = "cancelled"
        execution.completed_at = datetime.now()
    
    await db.commit()
    await db.refresh(execution)
    
    logger.info(f"Execution controlled: {execution_id} - {request.action}")
    return execution


@router.get("/status/{thread_id}", response_model=WorkflowStatusResponse)
async def get_workflow_status(
    thread_id: str,
    current_user: User = Depends(get_current_user),
):
    """获取工作流实时状态"""
    
    try:
        status = await workflow_engine.get_workflow_status(thread_id)
        return status
    except Exception as e:
        logger.error(f"Failed to get workflow status: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


# ==================== 节点执行记录 ====================

@router.get("/executions/{execution_id}/nodes", response_model=list[WorkflowNodeExecutionResponse])
async def list_execution_nodes(
    execution_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """获取节点执行记录"""
    
    result = await db.execute(
        select(WorkflowNodeExecution)
        .where(WorkflowNodeExecution.execution_id == execution_id)
        .order_by(WorkflowNodeExecution.created_at)
    )
    nodes = result.scalars().all()
    
    return nodes


# ==================== 工作流可视化 ====================

@router.post("/visualize", response_model=WorkflowVisualizationResponse)
async def visualize_workflow(
    request: WorkflowVisualizationRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """生成工作流可视化图"""
    
    # 获取工作流
    result = await db.execute(select(Workflow).where(Workflow.id == request.workflow_id))
    workflow = result.scalar_one_or_none()
    
    if not workflow:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Workflow not found"
        )
    
    # 生成 Mermaid 图
    if request.format == "mermaid":
        mermaid_content = _generate_mermaid_graph(workflow.definition)
        
        # 如果需要包含执行状态
        if request.include_execution and request.execution_id:
            mermaid_content = await _add_execution_status(
                mermaid_content,
                request.execution_id,
                db
            )
        
        return WorkflowVisualizationResponse(
            format="mermaid",
            content=mermaid_content,
            metadata={"workflow_name": workflow.name}
        )
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported format"
        )


def _generate_mermaid_graph(definition: dict) -> str:
    """生成 Mermaid 流程图"""
    
    nodes = definition.get("nodes", [])
    edges = definition.get("edges", [])
    
    lines = ["graph TD"]
    
    # 添加节点
    for node in nodes:
        node_id = node.get("id", "")
        node_name = node.get("name", "")
        node_type = node.get("type", "")
        
        # 根据节点类型设置样式
        style = ""
        if node_type == "start":
            style = "([{}])".format(node_name)
        elif node_type == "end":
            style = "(({}))".format(node_name)
        else:
            style = "[{}]".format(node_name)
        
        lines.append(f"    {node_id}{style}")
    
    # 添加边
    for edge in edges:
        from_node = edge.get("from", "")
        to_node = edge.get("to", "")
        label = edge.get("label", "")
        
        if label:
            lines.append(f"    {from_node} -->|{label}| {to_node}")
        else:
            lines.append(f"    {from_node} --> {to_node}")
    
    return "\n".join(lines)


async def _add_execution_status(mermaid_content: str, execution_id: int, db: AsyncSession) -> str:
    """添加执行状态到可视化图"""
    
    # 获取节点执行状态
    result = await db.execute(
        select(WorkflowNodeExecution)
        .where(WorkflowNodeExecution.execution_id == execution_id)
    )
    nodes = result.scalars().all()
    
    # 为不同状态的节点添加样式
    status_styles = {
        "completed": "fill:#90EE90",
        "failed": "fill:#FFB6C1",
        "running": "fill:#87CEEB",
        "pending": "fill:#D3D3D3"
    }
    
    for node in nodes:
        style = status_styles.get(node.status, "")
        if style:
            mermaid_content += f"\n    style {node.node_name} {style}"
    
    return mermaid_content


# ==================== 工作流模板 ====================

@router.post("/templates", response_model=WorkflowTemplateResponse, status_code=status.HTTP_201_CREATED)
async def create_template(
    template_data: WorkflowTemplateCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """创建工作流模板"""
    
    # 创建模板（标记为模板）
    workflow = Workflow(
        name=template_data.name,
        description=template_data.description,
        workflow_type=template_data.workflow_type,
        definition=template_data.definition,
        config=template_data.config,
        is_active=True,
        is_template=True
    )
    
    db.add(workflow)
    await db.commit()
    await db.refresh(workflow)
    
    logger.info(f"Workflow template created: {workflow.id} - {workflow.name}")
    return workflow


@router.get("/templates", response_model=WorkflowListResponse)
async def list_templates(
    workflow_type: Optional[str] = None,
    page: int = 1,
    page_size: int = 20,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """获取工作流模板列表"""
    
    # 只查询模板
    conditions = [Workflow.is_template == True]
    
    if workflow_type:
        conditions.append(Workflow.workflow_type == workflow_type)
    
    query = select(Workflow).where(and_(*conditions))
    query = query.order_by(desc(Workflow.created_at))
    
    result = await db.execute(query.offset((page - 1) * page_size).limit(page_size))
    templates = result.scalars().all()
    
    # 获取总数
    count_query = select(func.count()).select_from(Workflow).where(and_(*conditions))
    total_result = await db.execute(count_query)
    total = total_result.scalar()
    
    return WorkflowListResponse(
        items=templates,
        total=total,
        page=page,
        page_size=page_size
    )


@router.post("/templates/{template_id}/instantiate", response_model=WorkflowResponse)
async def instantiate_template(
    template_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """从模板创建工作流实例"""
    
    # 获取模板
    result = await db.execute(
        select(Workflow).where(Workflow.id == template_id)
    )
    template = result.scalar_one_or_none()
    
    if not template or not template.is_template:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Template not found"
        )
    
    # 创建实例（复制模板定义，但不是模板）
    workflow = Workflow(
        name=f"{template.name} (Instance)",
        description=template.description,
        workflow_type=template.workflow_type,
        definition=template.definition.copy(),
        config=template.config.copy() if template.config else None,
        is_active=True,
        is_template=False
    )
    
    db.add(workflow)
    await db.commit()
    await db.refresh(workflow)
    
    logger.info(f"Workflow instantiated from template: {workflow.id} - {template.id}")
    return workflow
