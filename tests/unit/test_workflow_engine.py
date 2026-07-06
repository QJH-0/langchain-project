"""工作流引擎单元测试"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime

from wxai.services.workflow_engine import WorkflowEngine, WorkflowState


@pytest.fixture
def workflow_engine():
    """创建工作流引擎实例"""
    return WorkflowEngine()


@pytest.fixture
def sample_state():
    """创建示例工作流状态"""
    return {
        "input_data": {"keywords": ["AI", "tech"]},
        "thread_id": "test-thread-123",
        "execution_id": 1,
        "current_node": None,
        "completed_nodes": [],
        "failed_nodes": [],
        "intermediate_data": {},
        "errors": [],
        "output_data": None
    }


class TestWorkflowEngine:
    """工作流引擎测试"""
    
    @pytest.mark.asyncio
    async def test_initialize(self, workflow_engine):
        """测试工作流引擎初始化"""
        # Mock checkpointer
        with patch.object(workflow_engine, '_checkpointer') as mock_saver:
            mock_saver.setup = AsyncMock()
            
            await workflow_engine.initialize()
            
            assert workflow_engine._initialized is True
            mock_saver.setup.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_planner_node(self, workflow_engine, sample_state):
        """测试规划节点"""
        result = await workflow_engine._planner_node(sample_state)
        
        assert result["current_node"] == "planner"
        assert "planner" in result["completed_nodes"]
        assert "plan" in result["intermediate_data"]
        assert result["intermediate_data"]["plan"]["keywords"] == ["AI", "tech"]
    
    @pytest.mark.asyncio
    async def test_crawler_node(self, workflow_engine, sample_state):
        """测试采集节点"""
        # 设置前置状态
        sample_state["intermediate_data"]["plan"] = {
            "sources": ["https://example.com"],
            "keywords": ["AI"]
        }
        
        result = await workflow_engine._crawler_node(sample_state)
        
        assert result["current_node"] == "crawler"
        assert "crawler" in result["completed_nodes"]
        assert "crawled_data" in result["intermediate_data"]
    
    @pytest.mark.asyncio
    async def test_processor_node(self, workflow_engine, sample_state):
        """测试处理节点"""
        # 设置前置状态
        sample_state["intermediate_data"]["crawled_data"] = {
            "articles": [],
            "total_count": 0
        }
        
        result = await workflow_engine._processor_node(sample_state)
        
        assert result["current_node"] == "processor"
        assert "processor" in result["completed_nodes"]
        assert "processed_data" in result["intermediate_data"]
    
    @pytest.mark.asyncio
    async def test_formatter_node(self, workflow_engine, sample_state):
        """测试格式化节点"""
        # 设置前置状态
        sample_state["intermediate_data"]["processed_data"] = {
            "articles": []
        }
        
        result = await workflow_engine._formatter_node(sample_state)
        
        assert result["current_node"] == "formatter"
        assert "formatter" in result["completed_nodes"]
        assert "formatted_data" in result["intermediate_data"]
    
    @pytest.mark.asyncio
    async def test_reviewer_node_auto_approve(self, workflow_engine, sample_state):
        """测试审核节点（自动审核）"""
        # 设置前置状态
        sample_state["intermediate_data"]["formatted_data"] = {
            "title": "Test",
            "content": "Test content"
        }
        sample_state["input_data"]["require_human_review"] = False
        
        result = await workflow_engine._reviewer_node(sample_state)
        
        assert result["current_node"] == "reviewer"
        assert "reviewer" in result["completed_nodes"]
        assert "review_result" in result["intermediate_data"]
        assert result["intermediate_data"]["review_result"]["approved"] is True
    
    @pytest.mark.asyncio
    async def test_reviewer_node_human_review(self, workflow_engine, sample_state):
        """测试审核节点（人工审核）"""
        # 设置前置状态
        sample_state["intermediate_data"]["formatted_data"] = {
            "title": "Test",
            "content": "Test content"
        }
        sample_state["input_data"]["require_human_review"] = True
        
        # Mock interrupt
        with patch('wxai.services.workflow_engine.interrupt') as mock_interrupt:
            mock_interrupt.return_value = {"approved": True, "comments": "Approved"}
            
            result = await workflow_engine._reviewer_node(sample_state)
            
            assert result["current_node"] == "reviewer"
            assert "reviewer" in result["completed_nodes"]
            mock_interrupt.assert_called_once()
    
    def test_should_publish_approve(self, workflow_engine, sample_state):
        """测试发布决策（批准）"""
        sample_state["intermediate_data"]["review_result"] = {"approved": True}
        
        decision = workflow_engine._should_publish(sample_state)
        
        assert decision == "approve"
    
    def test_should_publish_reject(self, workflow_engine, sample_state):
        """测试发布决策（拒绝）"""
        sample_state["intermediate_data"]["review_result"] = {"approved": False}
        
        decision = workflow_engine._should_publish(sample_state)
        
        assert decision == "reject"
    
    def test_should_publish_revise(self, workflow_engine, sample_state):
        """测试发布决策（修改）"""
        sample_state["intermediate_data"]["review_result"] = {"revise": True}
        
        decision = workflow_engine._should_publish(sample_state)
        
        assert decision == "revise"
    
    @pytest.mark.asyncio
    async def test_publisher_node(self, workflow_engine, sample_state):
        """测试发布节点"""
        # 设置前置状态
        sample_state["intermediate_data"]["formatted_data"] = {
            "title": "Test",
            "content": "Test content"
        }
        
        result = await workflow_engine._publisher_node(sample_state)
        
        assert result["current_node"] == "publisher"
        assert "publisher" in result["completed_nodes"]
        assert "publish_result" in result["intermediate_data"]
        assert result["output_data"] is not None
    
    @pytest.mark.asyncio
    async def test_node_error_handling(self, workflow_engine, sample_state):
        """测试节点错误处理"""
        # 模拟节点错误
        with patch.object(workflow_engine, '_planner_node', side_effect=Exception("Test error")):
            result = await workflow_engine._planner_node(sample_state)
            
            assert "planner" in result["failed_nodes"]
            assert len(result["errors"]) > 0
            assert result["errors"][0]["node"] == "planner"


class TestWorkflowState:
    """工作流状态测试"""
    
    def test_workflow_state_structure(self, sample_state):
        """测试工作流状态结构"""
        assert "input_data" in sample_state
        assert "thread_id" in sample_state
        assert "execution_id" in sample_state
        assert "current_node" in sample_state
        assert "completed_nodes" in sample_state
        assert "failed_nodes" in sample_state
        assert "intermediate_data" in sample_state
        assert "errors" in sample_state
        assert "output_data" in sample_state
    
    def test_workflow_state_defaults(self):
        """测试工作流状态默认值"""
        state = WorkflowState(
            input_data={},
            thread_id="test",
            execution_id=1,
            current_node=None,
            completed_nodes=[],
            failed_nodes=[],
            intermediate_data={},
            errors=[],
            output_data=None
        )
        
        assert state["current_node"] is None
        assert state["completed_nodes"] == []
        assert state["failed_nodes"] == []
        assert state["errors"] == []
