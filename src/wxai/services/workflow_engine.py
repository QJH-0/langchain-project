"""工作流引擎服务 - 基于 LangGraph"""

import asyncio
import logging
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Dict, Optional, TypedDict
from uuid import uuid4

from langgraph.graph import StateGraph, END
from langgraph.graph.state import CompiledStateGraph
from langgraph.checkpoint.postgres import PostgresSaver
from langgraph.checkpoint.memory import MemorySaver
from langgraph.store.postgres import PostgresStore
from langgraph.store.memory import InMemoryStore

# SqliteSaver 为可选依赖
try:
    from langgraph.checkpoint.sqlite import SqliteSaver
    SQLITE_SAVER_AVAILABLE = True
except ImportError:
    SqliteSaver = None
    SQLITE_SAVER_AVAILABLE = False
from langgraph.types import Command, interrupt
from sqlalchemy.ext.asyncio import AsyncSession

from wxai.core.config import settings, DatabaseType
from wxai.models.workflow import Workflow, WorkflowExecution, WorkflowNodeExecution
from wxai.schemas.workflow import (
    WorkflowExecutionCreate,
    WorkflowExecutionResponse,
    WorkflowStatusResponse,
)

logger = logging.getLogger(__name__)


# 类型别名
WorkflowGraph = CompiledStateGraph


@dataclass
class WorkflowDefinition:
    """工作流定义"""
    description: str
    graph_like: Optional[WorkflowGraph] = None


# 工作流注册表
workflows: Dict[str, WorkflowDefinition] = {}


# 工作流状态定义
class WorkflowState(TypedDict):
    """工作流状态"""
    
    # 输入数据
    input_data: Dict[str, Any]
    
    # 执行信息
    thread_id: str
    execution_id: int
    
    # 节点状态
    current_node: Optional[str]
    completed_nodes: list[str]
    failed_nodes: list[str]
    
    # 中间数据
    intermediate_data: Dict[str, Any]
    
    # 错误信息
    errors: list[Dict[str, Any]]
    
    # 输出数据
    output_data: Optional[Dict[str, Any]]


class WorkflowEngine:
    """工作流引擎"""
    
    def __init__(self):
        self._checkpointer: Optional[PostgresSaver] = None
        self._store: Optional[PostgresStore | InMemoryStore] = None
        self._graphs: Dict[str, WorkflowGraph] = {}
        self._initialized = False
    
    async def initialize(self):
        """初始化工作流引擎"""
        if self._initialized:
            return
        
        try:
            # 根据配置初始化 checkpointer 和 store
            if settings.DATABASE_TYPE == DatabaseType.POSTGRES:
                # PostgresSaver 使用 psycopg，需要去掉 SQLAlchemy 的 +asyncpg 后缀
                pg_url = settings.DATABASE_URL.replace("postgresql+asyncpg://", "postgresql://")
                self._checkpointer = PostgresSaver.from_conn_string(pg_url)
                await self._checkpointer.setup()
                self._store = PostgresStore.from_conn_string(pg_url)
                if hasattr(self._store, "setup"):
                    await self._store.setup()
                logger.info("PostgreSQL checkpointer and store initialized")
            else:
                # SQLite 模式
                if SQLITE_SAVER_AVAILABLE:
                    checkpoint_path = f"sqlite:///{settings.WORKFLOW_CHECKPOINT_DB}"
                    self._checkpointer = SqliteSaver.from_conn_string(checkpoint_path)
                    logger.info(f"SQLite checkpointer initialized: {checkpoint_path}")
                else:
                    # langgraph-checkpoint-sqlite 未安装，降级到内存
                    self._checkpointer = MemorySaver()
                    logger.warning("SqliteSaver not available (install langgraph-checkpoint-sqlite), using MemorySaver")
                self._store = InMemoryStore()
                logger.info("InMemoryStore initialized")
            
            # 注册预定义工作流
            await self._register_workflows()
            
            self._initialized = True
            logger.info("Workflow engine initialized successfully")
        
        except Exception as e:
            logger.error(f"Failed to initialize workflow engine: {e}")
            logger.warning("Workflow engine will run in degraded mode (no persistence)")
            # 降级：使用内存存储，不阻断启动
            self._store = InMemoryStore()
            self._initialized = False
    
    async def _register_workflows(self):
        """注册预定义工作流"""
        # 注册新闻处理工作流
        workflow_graph = self._create_news_processing_workflow()
        # 设置 checkpointer 和 store
        workflow_graph.checkpointer = self._checkpointer
        workflow_graph.store = self._store
        
        workflows["news_processing"] = WorkflowDefinition(
            description="新闻处理工作流：采集 → 处理 → 格式化 → 审核 → 发布",
            graph_like=workflow_graph
        )
        self._graphs["news_processing"] = workflow_graph
        logger.info("Registered news_processing workflow")
        
        # 可以在这里注册更多工作流
        # self._graphs["blog_publishing"] = self._create_blog_publishing_workflow()
    
    def get_workflow(self, workflow_id: str) -> WorkflowGraph:
        """获取工作流图"""
        if workflow_id not in self._graphs:
            raise ValueError(f"Workflow '{workflow_id}' not found")
        return self._graphs[workflow_id]
    
    def get_all_workflows(self) -> Dict[str, WorkflowDefinition]:
        """获取所有工作流定义"""
        return workflows
    
    def _create_news_processing_workflow(self) -> StateGraph:
        """创建新闻处理工作流"""
        
        workflow = StateGraph(WorkflowState)
        
        # 添加节点
        workflow.add_node("planner", self._planner_node)
        workflow.add_node("crawler", self._crawler_node)
        workflow.add_node("processor", self._processor_node)
        workflow.add_node("formatter", self._formatter_node)
        workflow.add_node("reviewer", self._reviewer_node)
        workflow.add_node("publisher", self._publisher_node)
        
        # 定义边
        workflow.set_entry_point("planner")
        workflow.add_edge("planner", "crawler")
        workflow.add_edge("crawler", "processor")
        workflow.add_edge("processor", "formatter")
        workflow.add_edge("formatter", "reviewer")
        workflow.add_conditional_edges(
            "reviewer",
            self._should_publish,
            {
                "approve": "publisher",
                "reject": END,
                "revise": "processor"
            }
        )
        workflow.add_edge("publisher", END)
        
        return workflow.compile(checkpointer=self._checkpointer)
    
    async def _planner_node(self, state: WorkflowState) -> WorkflowState:
        """规划节点 - 分析输入并制定执行计划"""
        logger.info(f"Planner node started for thread {state['thread_id']}")
        
        try:
            # 更新当前节点
            state["current_node"] = "planner"
            
            # 分析输入数据
            input_data = state.get("input_data", {})
            
            # 制定执行计划
            plan = {
                "sources": input_data.get("sources", []),
                "keywords": input_data.get("keywords", []),
                "categories": input_data.get("categories", []),
                "priority": input_data.get("priority", "normal")
            }
            
            # 保存到中间数据
            state["intermediate_data"]["plan"] = plan
            
            # 标记完成
            state["completed_nodes"].append("planner")
            
            logger.info(f"Planner node completed for thread {state['thread_id']}")
            return state
        
        except Exception as e:
            logger.error(f"Planner node failed for thread {state['thread_id']}: {e}")
            state["errors"].append({
                "node": "planner",
                "error": str(e),
                "timestamp": datetime.now().isoformat()
            })
            state["failed_nodes"].append("planner")
            return state
    
    async def _crawler_node(self, state: WorkflowState) -> WorkflowState:
        """采集节点 - 执行新闻采集"""
        logger.info(f"Crawler node started for thread {state['thread_id']}")
        
        try:
            state["current_node"] = "crawler"
            
            # 获取执行计划
            plan = state["intermediate_data"].get("plan", {})
            
            # 这里应该调用实际的采集服务
            # 暂时模拟采集结果
            crawled_data = {
                "articles": [],
                "sources_used": plan.get("sources", []),
                "total_count": 0
            }
            
            state["intermediate_data"]["crawled_data"] = crawled_data
            state["completed_nodes"].append("crawler")
            
            logger.info(f"Crawler node completed for thread {state['thread_id']}")
            return state
        
        except Exception as e:
            logger.error(f"Crawler node failed for thread {state['thread_id']}: {e}")
            state["errors"].append({
                "node": "crawler",
                "error": str(e),
                "timestamp": datetime.now().isoformat()
            })
            state["failed_nodes"].append("crawler")
            return state
    
    async def _processor_node(self, state: WorkflowState) -> WorkflowState:
        """处理节点 - AI 处理内容"""
        logger.info(f"Processor node started for thread {state['thread_id']}")
        
        try:
            state["current_node"] = "processor"
            
            # 获取采集的数据
            crawled_data = state["intermediate_data"].get("crawled_data", {})
            
            # 这里应该调用 AI 处理服务
            # 暂时模拟处理结果
            processed_data = {
                "articles": [],
                "summaries": [],
                "tags": []
            }
            
            state["intermediate_data"]["processed_data"] = processed_data
            state["completed_nodes"].append("processor")
            
            logger.info(f"Processor node completed for thread {state['thread_id']}")
            return state
        
        except Exception as e:
            logger.error(f"Processor node failed for thread {state['thread_id']}: {e}")
            state["errors"].append({
                "node": "processor",
                "error": str(e),
                "timestamp": datetime.now().isoformat()
            })
            state["failed_nodes"].append("processor")
            return state
    
    async def _formatter_node(self, state: WorkflowState) -> WorkflowState:
        """格式化节点 - 格式化输出"""
        logger.info(f"Formatter node started for thread {state['thread_id']}")
        
        try:
            state["current_node"] = "formatter"
            
            # 获取处理后的数据
            processed_data = state["intermediate_data"].get("processed_data", {})
            
            # 格式化为最终输出
            formatted_data = {
                "title": "",
                "content": "",
                "summary": "",
                "tags": []
            }
            
            state["intermediate_data"]["formatted_data"] = formatted_data
            state["completed_nodes"].append("formatter")
            
            logger.info(f"Formatter node completed for thread {state['thread_id']}")
            return state
        
        except Exception as e:
            logger.error(f"Formatter node failed for thread {state['thread_id']}: {e}")
            state["errors"].append({
                "node": "formatter",
                "error": str(e),
                "timestamp": datetime.now().isoformat()
            })
            state["failed_nodes"].append("formatter")
            return state
    
    async def _reviewer_node(self, state: WorkflowState) -> WorkflowState:
        """审核节点 - 人工审核或自动审核"""
        logger.info(f"Reviewer node started for thread {state['thread_id']}")
        
        try:
            state["current_node"] = "reviewer"
            
            # 获取格式化后的数据
            formatted_data = state["intermediate_data"].get("formatted_data", {})
            
            # 检查是否需要人工审核
            require_human_review = state.get("input_data", {}).get("require_human_review", False)
            
            if require_human_review:
                # 人工审核 - 使用 interrupt
                review_result = interrupt({
                    "type": "human_review",
                    "data": formatted_data,
                    "message": "请审核以下内容"
                })
                
                state["intermediate_data"]["review_result"] = review_result
            else:
                # 自动审核
                review_result = {
                    "approved": True,
                    "comments": "自动审核通过"
                }
                state["intermediate_data"]["review_result"] = review_result
            
            state["completed_nodes"].append("reviewer")
            
            logger.info(f"Reviewer node completed for thread {state['thread_id']}")
            return state
        
        except Exception as e:
            logger.error(f"Reviewer node failed for thread {state['thread_id']}: {e}")
            state["errors"].append({
                "node": "reviewer",
                "error": str(e),
                "timestamp": datetime.now().isoformat()
            })
            state["failed_nodes"].append("reviewer")
            return state
    
    def _should_publish(self, state: WorkflowState) -> str:
        """决定是否发布"""
        review_result = state["intermediate_data"].get("review_result", {})
        
        if review_result.get("approved", False):
            return "approve"
        elif review_result.get("revise", False):
            return "revise"
        else:
            return "reject"
    
    async def _publisher_node(self, state: WorkflowState) -> WorkflowState:
        """发布节点 - 发布到目标平台"""
        logger.info(f"Publisher node started for thread {state['thread_id']}")
        
        try:
            state["current_node"] = "publisher"
            
            # 获取审核通过的数据
            formatted_data = state["intermediate_data"].get("formatted_data", {})
            
            # 这里应该调用发布服务（如微信发布）
            # 暂时模拟发布结果
            publish_result = {
                "published": True,
                "platform": "wechat",
                "url": "",
                "draft_id": ""
            }
            
            state["intermediate_data"]["publish_result"] = publish_result
            state["output_data"] = publish_result
            state["completed_nodes"].append("publisher")
            
            logger.info(f"Publisher node completed for thread {state['thread_id']}")
            return state
        
        except Exception as e:
            logger.error(f"Publisher node failed for thread {state['thread_id']}: {e}")
            state["errors"].append({
                "node": "publisher",
                "error": str(e),
                "timestamp": datetime.now().isoformat()
            })
            state["failed_nodes"].append("publisher")
            return state
    
    async def _handle_input(
        self,
        input_data: Dict[str, Any],
        graph: StateGraph,
        thread_id: str
    ) -> tuple[Dict[str, Any], Dict[str, Any]]:
        """
        处理用户输入并检测是否需要恢复中断
        
        Returns:
            (kwargs, config) 用于工作流调用的参数
        """
        config = {
            "configurable": {
                "thread_id": thread_id
            }
        }
        
        # 检查是否存在需要恢复的中断任务
        try:
            state = await graph.aget_state(config=config)
            interrupted_tasks = [
                task for task in state.tasks if hasattr(task, "interrupts") and task.interrupts
            ]
            
            if interrupted_tasks:
                # 存在中断，将输入数据作为恢复数据
                logger.info(f"Resuming from interrupt for thread {thread_id}")
                kwargs = {
                    "input": Command(resume=input_data),
                    "config": config
                }
            else:
                # 不存在中断，正常执行
                initial_state: WorkflowState = {
                    "input_data": input_data,
                    "thread_id": thread_id,
                    "execution_id": 0,
                    "current_node": None,
                    "completed_nodes": [],
                    "failed_nodes": [],
                    "intermediate_data": {},
                    "errors": [],
                    "output_data": None
                }
                kwargs = {
                    "input": initial_state,
                    "config": config
                }
        except Exception as e:
            logger.warning(f"Failed to check for interrupts: {e}, proceeding with normal execution")
            # 降级到正常执行
            initial_state: WorkflowState = {
                "input_data": input_data,
                "thread_id": thread_id,
                "execution_id": 0,
                "current_node": None,
                "completed_nodes": [],
                "failed_nodes": [],
                "intermediate_data": {},
                "errors": [],
                "output_data": None
            }
            kwargs = {
                "input": initial_state,
                "config": config
            }
        
        return kwargs, config
    
    async def trigger_workflow(
        self,
        workflow_type: str,
        input_data: Dict[str, Any],
        thread_id: Optional[str] = None,
        execution_id: Optional[int] = None
    ) -> Dict[str, Any]:
        """触发工作流执行"""
        
        if not self._initialized:
            await self.initialize()
        
        # 生成 thread_id
        if thread_id is None:
            thread_id = str(uuid4())
        
        # 获取工作流图
        graph = self._graphs.get(workflow_type)
        if graph is None:
            raise ValueError(f"Workflow type '{workflow_type}' not found")
        
        # 处理输入并检测中断
        kwargs, config = await self._handle_input(input_data, graph, thread_id)
        
        try:
            # 执行工作流
            result = await graph.ainvoke(**kwargs)
            
            return {
                "thread_id": thread_id,
                "status": "completed",
                "output_data": result.get("output_data"),
                "completed_nodes": result.get("completed_nodes", []),
                "failed_nodes": result.get("failed_nodes", []),
                "errors": result.get("errors", [])
            }
        
        except Exception as e:
            logger.error(f"Workflow execution failed: {e}")
            return {
                "thread_id": thread_id,
                "status": "failed",
                "error": str(e)
            }
    
    async def get_workflow_status(self, thread_id: str) -> WorkflowStatusResponse:
        """获取工作流状态"""
        
        if not self._initialized:
            await self.initialize()
        
        # 获取默认工作流图
        graph = self._graphs.get("news_processing")
        if graph is None:
            raise RuntimeError("Workflow engine not initialized")
        
        # 获取当前状态
        config = {
            "configurable": {
                "thread_id": thread_id
            }
        }
        
        try:
            state_snapshot = await graph.aget_state(config)
            current_state = state_snapshot.values if state_snapshot else {}
            
            # 计算进度
            completed_nodes = current_state.get("completed_nodes", [])
            failed_nodes = current_state.get("failed_nodes", [])
            total_nodes = 6  # planner, crawler, processor, formatter, reviewer, publisher
            progress = len(completed_nodes) / total_nodes if total_nodes > 0 else 0
            
            return WorkflowStatusResponse(
                thread_id=thread_id,
                status="running" if current_state.get("current_node") else "completed",
                current_node=current_state.get("current_node"),
                completed_nodes=completed_nodes,
                failed_nodes=failed_nodes,
                progress=progress
            )
        
        except Exception as e:
            logger.error(f"Failed to get workflow status: {e}")
            raise
    
    async def resume_workflow(
        self,
        thread_id: str,
        resume_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """恢复工作流执行（用于人工审核后恢复）"""
        
        if not self._initialized:
            await self.initialize()
        
        # 获取工作流图
        graph = self._graphs.get("news_processing")
        if graph is None:
            raise ValueError("Workflow type 'news_processing' not found")
        
        # 配置
        config = {
            "configurable": {
                "thread_id": thread_id
            }
        }
        
        try:
            # 使用 Command resume 恢复执行
            result = await graph.ainvoke(
                Command(resume=resume_data),
                config
            )
            
            return {
                "thread_id": thread_id,
                "status": "completed",
                "output_data": result.get("output_data"),
                "completed_nodes": result.get("completed_nodes", []),
                "failed_nodes": result.get("failed_nodes", []),
                "errors": result.get("errors", [])
            }
        
        except Exception as e:
            logger.error(f"Failed to resume workflow: {e}")
            return {
                "thread_id": thread_id,
                "status": "failed",
                "error": str(e)
            }
    
    async def stream_workflow(
        self,
        workflow_type: str,
        input_data: Dict[str, Any],
        thread_id: Optional[str] = None
    ):
        """流式执行工作流，返回生成器"""
        
        if not self._initialized:
            await self.initialize()
        
        # 生成 thread_id
        if thread_id is None:
            thread_id = str(uuid4())
        
        # 获取工作流图
        graph = self._graphs.get(workflow_type)
        if graph is None:
            raise ValueError(f"Workflow type '{workflow_type}' not found")
        
        # 处理输入并检测中断
        kwargs, config = await self._handle_input(input_data, graph, thread_id)
        
        try:
            # 流式执行工作流
            async for event in graph.astream(**kwargs, stream_mode=["updates", "values"]):
                yield {
                    "thread_id": thread_id,
                    "event": event
                }
            
            yield {
                "thread_id": thread_id,
                "status": "completed",
                "done": True
            }
        
        except Exception as e:
            logger.error(f"Workflow streaming failed: {e}")
            yield {
                "thread_id": thread_id,
                "status": "failed",
                "error": str(e),
                "done": True
            }


# 全局工作流引擎实例
workflow_engine = WorkflowEngine()
