"""工作流 API 集成测试"""

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession


@pytest.mark.asyncio
class TestWorkflowAPI:
    """工作流 API 集成测试"""
    
    async def test_create_workflow(self, async_client: AsyncClient, auth_headers: dict):
        """测试创建工作流"""
        workflow_data = {
            "name": "Test Workflow",
            "description": "Test workflow for integration testing",
            "workflow_type": "news_processing",
            "definition": {
                "nodes": [
                    {"id": "start", "name": "Start", "type": "start"},
                    {"id": "end", "name": "End", "type": "end"}
                ],
                "edges": [
                    {"from": "start", "to": "end"}
                ]
            },
            "config": {},
            "is_active": True,
            "is_template": False
        }
        
        response = await async_client.post(
            "/api/v1/workflows",
            json=workflow_data,
            headers=auth_headers
        )
        
        assert response.status_code == 201
        data = response.json()
        assert data["name"] == "Test Workflow"
        assert data["workflow_type"] == "news_processing"
        assert "id" in data
    
    async def test_list_workflows(self, async_client: AsyncClient, auth_headers: dict):
        """测试获取工作流列表"""
        response = await async_client.get(
            "/api/v1/workflows",
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "items" in data
        assert "total" in data
        assert isinstance(data["items"], list)
    
    async def test_get_workflow(self, async_client: AsyncClient, auth_headers: dict):
        """测试获取工作流详情"""
        # 先创建一个工作流
        workflow_data = {
            "name": "Get Test Workflow",
            "description": "Test workflow",
            "workflow_type": "news_processing",
            "definition": {"nodes": [], "edges": []},
            "is_active": True
        }
        
        create_response = await async_client.post(
            "/api/v1/workflows",
            json=workflow_data,
            headers=auth_headers
        )
        workflow_id = create_response.json()["id"]
        
        # 获取工作流详情
        response = await async_client.get(
            f"/api/v1/workflows/{workflow_id}",
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == workflow_id
        assert data["name"] == "Get Test Workflow"
    
    async def test_update_workflow(self, async_client: AsyncClient, auth_headers: dict):
        """测试更新工作流"""
        # 先创建一个工作流
        workflow_data = {
            "name": "Update Test Workflow",
            "description": "Test workflow",
            "workflow_type": "news_processing",
            "definition": {"nodes": [], "edges": []},
            "is_active": True
        }
        
        create_response = await async_client.post(
            "/api/v1/workflows",
            json=workflow_data,
            headers=auth_headers
        )
        workflow_id = create_response.json()["id"]
        
        # 更新工作流
        update_data = {
            "name": "Updated Workflow Name",
            "description": "Updated description"
        }
        
        response = await async_client.put(
            f"/api/v1/workflows/{workflow_id}",
            json=update_data,
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["name"] == "Updated Workflow Name"
        assert data["description"] == "Updated description"
    
    async def test_delete_workflow(self, async_client: AsyncClient, auth_headers: dict):
        """测试删除工作流"""
        # 先创建一个工作流
        workflow_data = {
            "name": "Delete Test Workflow",
            "description": "Test workflow",
            "workflow_type": "news_processing",
            "definition": {"nodes": [], "edges": []},
            "is_active": True
        }
        
        create_response = await async_client.post(
            "/api/v1/workflows",
            json=workflow_data,
            headers=auth_headers
        )
        workflow_id = create_response.json()["id"]
        
        # 删除工作流
        response = await async_client.delete(
            f"/api/v1/workflows/{workflow_id}",
            headers=auth_headers
        )
        
        assert response.status_code == 204
        
        # 验证删除
        get_response = await async_client.get(
            f"/api/v1/workflows/{workflow_id}",
            headers=auth_headers
        )
        assert get_response.status_code == 404
    
    async def test_trigger_workflow(self, async_client: AsyncClient, auth_headers: dict):
        """测试触发工作流"""
        # 先创建一个工作流
        workflow_data = {
            "name": "Trigger Test Workflow",
            "description": "Test workflow",
            "workflow_type": "news_processing",
            "definition": {"nodes": [], "edges": []},
            "is_active": True
        }
        
        create_response = await async_client.post(
            "/api/v1/workflows",
            json=workflow_data,
            headers=auth_headers
        )
        workflow_id = create_response.json()["id"]
        
        # 触发工作流
        trigger_data = {
            "workflow_id": workflow_id,
            "trigger_type": "manual",
            "input_data": {"keywords": ["test"]},
            "async_execution": False
        }
        
        response = await async_client.post(
            "/api/v1/workflows/trigger",
            json=trigger_data,
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["workflow_id"] == workflow_id
        assert data["trigger_type"] == "manual"
        assert "thread_id" in data
    
    async def test_get_execution(self, async_client: AsyncClient, auth_headers: dict):
        """测试获取执行详情"""
        # 先创建并触发工作流
        workflow_data = {
            "name": "Execution Test Workflow",
            "description": "Test workflow",
            "workflow_type": "news_processing",
            "definition": {"nodes": [], "edges": []},
            "is_active": True
        }
        
        create_response = await async_client.post(
            "/api/v1/workflows",
            json=workflow_data,
            headers=auth_headers
        )
        workflow_id = create_response.json()["id"]
        
        trigger_data = {
            "workflow_id": workflow_id,
            "trigger_type": "manual",
            "async_execution": False
        }
        
        trigger_response = await async_client.post(
            "/api/v1/workflows/trigger",
            json=trigger_data,
            headers=auth_headers
        )
        execution_id = trigger_response.json()["id"]
        
        # 获取执行详情
        response = await async_client.get(
            f"/api/v1/workflows/executions/{execution_id}",
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == execution_id
        assert data["workflow_id"] == workflow_id
    
    async def test_list_executions(self, async_client: AsyncClient, auth_headers: dict):
        """测试获取执行列表"""
        response = await async_client.get(
            "/api/v1/workflows/executions",
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "items" in data
        assert "total" in data
        assert isinstance(data["items"], list)
    
    async def test_create_template(self, async_client: AsyncClient, auth_headers: dict):
        """测试创建工作流模板"""
        template_data = {
            "name": "Test Template",
            "description": "Test workflow template",
            "workflow_type": "news_processing",
            "definition": {
                "nodes": [
                    {"id": "start", "name": "Start", "type": "start"},
                    {"id": "end", "name": "End", "type": "end"}
                ],
                "edges": [
                    {"from": "start", "to": "end"}
                ]
            },
            "config": {}
        }
        
        response = await async_client.post(
            "/api/v1/workflows/templates",
            json=template_data,
            headers=auth_headers
        )
        
        assert response.status_code == 201
        data = response.json()
        assert data["name"] == "Test Template"
        assert data["is_template"] is True
    
    async def test_list_templates(self, async_client: AsyncClient, auth_headers: dict):
        """测试获取模板列表"""
        response = await async_client.get(
            "/api/v1/workflows/templates",
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "items" in data
        assert isinstance(data["items"], list)
    
    async def test_instantiate_template(self, async_client: AsyncClient, auth_headers: dict):
        """测试从模板创建工作流实例"""
        # 先创建模板
        template_data = {
            "name": "Instantiate Test Template",
            "description": "Test template",
            "workflow_type": "news_processing",
            "definition": {"nodes": [], "edges": []},
            "config": {}
        }
        
        template_response = await async_client.post(
            "/api/v1/workflows/templates",
            json=template_data,
            headers=auth_headers
        )
        template_id = template_response.json()["id"]
        
        # 从模板创建实例
        response = await async_client.post(
            f"/api/v1/workflows/templates/{template_id}/instantiate",
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["is_template"] is False
        assert "Instance" in data["name"]
    
    async def test_visualize_workflow(self, async_client: AsyncClient, auth_headers: dict):
        """测试工作流可视化"""
        # 先创建工作流
        workflow_data = {
            "name": "Visualize Test Workflow",
            "description": "Test workflow",
            "workflow_type": "news_processing",
            "definition": {
                "nodes": [
                    {"id": "start", "name": "Start", "type": "start"},
                    {"id": "process", "name": "Process", "type": "process"},
                    {"id": "end", "name": "End", "type": "end"}
                ],
                "edges": [
                    {"from": "start", "to": "process"},
                    {"from": "process", "to": "end"}
                ]
            },
            "is_active": True
        }
        
        create_response = await async_client.post(
            "/api/v1/workflows",
            json=workflow_data,
            headers=auth_headers
        )
        workflow_id = create_response.json()["id"]
        
        # 生成可视化
        viz_request = {
            "workflow_id": workflow_id,
            "format": "mermaid",
            "include_execution": False
        }
        
        response = await async_client.post(
            "/api/v1/workflows/visualize",
            json=viz_request,
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["format"] == "mermaid"
        assert "content" in data
        assert "graph TD" in data["content"]
    
    async def test_unauthorized_access(self, async_client: AsyncClient):
        """测试未授权访问"""
        response = await async_client.get("/api/v1/workflows")
        
        assert response.status_code == 401
