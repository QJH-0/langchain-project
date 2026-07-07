"""FastAPI-MCP 集成 - 将平台 API 暴露为 MCP Tools"""

import inspect
from typing import Dict, Any, List, Optional, Callable
from fastapi import FastAPI
import structlog

logger = structlog.get_logger(__name__)


class FastAPIMCPServer:
    """FastAPI MCP Server - 将 FastAPI 路由暴露为 MCP Tools"""

    def __init__(self, app: FastAPI):
        """
        初始化 FastAPI MCP Server

        Args:
            app: FastAPI 应用实例
        """
        self.app = app
        self._tools: Dict[str, Dict[str, Any]] = {}

    def discover_tools(self) -> List[Dict[str, Any]]:
        """
        从 FastAPI 应用中发现工具

        Returns:
            工具列表
        """
        tools = []

        for route in self.app.routes:
            # 只处理 GET 和 POST 路由
            if hasattr(route, 'methods') and route.methods:
                if 'GET' in route.methods or 'POST' in route.methods:
                    tool = self._route_to_tool(route)
                    if tool:
                        tools.append(tool)

        self._tools = {tool['name']: tool for tool in tools}
        logger.info(f"Discovered {len(tools)} tools from FastAPI routes")
        return tools

    def _route_to_tool(self, route) -> Optional[Dict[str, Any]]:
        """
        将 FastAPI 路由转换为 MCP 工具

        Args:
            route: FastAPI 路由

        Returns:
            MCP 工具定义
        """
        try:
            # 跳过健康检查和内部路由
            if hasattr(route, 'path'):
                path = route.path
                if path in ['/health', '/docs', '/openapi.json']:
                    return None

                # 生成工具名称
                tool_name = self._path_to_tool_name(path)

                # 获取路由描述
                description = getattr(route, 'summary', None) or getattr(route, 'description', None)
                if not description:
                    description = f"Call {path} endpoint"

                # 构建参数 Schema
                input_schema = self._build_input_schema(route)

                return {
                    "name": tool_name,
                    "description": description,
                    "inputSchema": input_schema
                }

        except Exception as e:
            logger.error(f"Failed to convert route to tool: {e}", path=getattr(route, 'path', 'unknown'))
            return None

    def _path_to_tool_name(self, path: str) -> str:
        """
        将路径转换为工具名称

        Args:
            path: 路径

        Returns:
            工具名称
        """
        # 移除路径参数
        clean_path = path
        if '{' in clean_path:
            clean_path = clean_path.split('{')[0]

        # 移除前导斜杠
        clean_path = clean_path.lstrip('/')

        # 替换斜杠为下划线
        tool_name = clean_path.replace('/', '_')

        # 移除末尾下划线
        tool_name = tool_name.rstrip('_')

        return tool_name

    def _build_input_schema(self, route) -> Dict[str, Any]:
        """
        构建输入 Schema

        Args:
            route: FastAPI 路由

        Returns:
            JSON Schema
        """
        schema = {
            "type": "object",
            "properties": {},
            "required": []
        }

        # TODO: 从路由的依赖项中提取参数
        # 这里使用简化版本，实际应该解析 FastAPI 的参数定义

        # 添加路径参数
        if hasattr(route, 'path_params'):
            for param in route.path_params:
                schema["properties"][param] = {
                    "type": "string",
                    "description": f"Path parameter: {param}"
                }
                schema["required"].append(param)

        # 添加查询参数
        if hasattr(route, 'query_params'):
            for param in route.query_params:
                schema["properties"][param] = {
                    "type": "string",
                    "description": f"Query parameter: {param}"
                }

        return schema

    async def call_tool(self, tool_name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """
        调用工具

        Args:
            tool_name: 工具名称
            arguments: 参数

        Returns:
            调用结果
        """
        if tool_name not in self._tools:
            return {
                "error": f"Tool not found: {tool_name}"
            }

        tool = self._tools[tool_name]

        # TODO: 实际调用 FastAPI 路由
        # 这里需要根据工具名称找到对应的路由并调用
        # 由于 FastAPI 的路由调用比较复杂，这里返回模拟数据

        logger.info(f"Calling FastAPI tool: {tool_name}", arguments=arguments)

        return {
            "tool_name": tool_name,
            "arguments": arguments,
            "result": f"Tool {tool_name} called successfully (mock result)"
        }

    def get_tool(self, tool_name: str) -> Optional[Dict[str, Any]]:
        """
        获取工具定义

        Args:
            tool_name: 工具名称

        Returns:
            工具定义
        """
        return self._tools.get(tool_name)


class FastAPIMCPAdapter:
    """FastAPI MCP 适配器 - 将平台 API 暴露为 MCP Server"""

    def __init__(self, app: FastAPI):
        """
        初始化适配器

        Args:
            app: FastAPI 应用实例
        """
        self.app = app
        self.server = FastAPIMCPServer(app)

    async def initialize(self):
        """初始化"""
        await self.server.discover_tools()
        logger.info("FastAPI MCP Adapter initialized")

    async def list_tools(self) -> List[Dict[str, Any]]:
        """获取工具列表"""
        return list(self.server._tools.values())

    async def call_tool(self, tool_name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """调用工具"""
        return await self.server.call_tool(tool_name, arguments)


# 全局 FastAPI MCP 适配器实例
_fastapi_mcp_adapter: Optional[FastAPIMCPAdapter] = None


def get_fastapi_mcp_adapter(app: Optional[FastAPI] = None) -> FastAPIMCPAdapter:
    """
    获取全局 FastAPI MCP 适配器

    Args:
        app: FastAPI 应用实例（首次调用时需要）

    Returns:
        FastAPI MCP 适配器
    """
    global _fastapi_mcp_adapter
    if _fastapi_mcp_adapter is None:
        if app is None:
            raise ValueError("FastAPI app is required for first initialization")
        _fastapi_mcp_adapter = FastAPIMCPAdapter(app)
    return _fastapi_mcp_adapter
