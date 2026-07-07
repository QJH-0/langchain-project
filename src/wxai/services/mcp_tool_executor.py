"""MCP 工具调用服务 - 超时控制、参数校验、结果格式化"""

import asyncio
import uuid
from datetime import datetime, timezone
from typing import Dict, Any, Optional
from sqlalchemy.ext.asyncio import AsyncSession
import structlog

from wxai.models.mcp import MCPServerConfig, MCPToolRegistration, MCPToolCallLog
from wxai.services.mcp_client import get_mcp_client_pool
from wxai.services.mcp_tool_registry import MCPToolRegistry
from wxai.core.config import settings

logger = structlog.get_logger(__name__)


class MCPToolExecutor:
    """MCP 工具调用服务"""

    def __init__(self, db: AsyncSession):
        self.db = db
        self.registry = MCPToolRegistry(db)
        self._default_timeout = 30  # 默认超时 30 秒

    async def call_tool(
        self,
        server_id: int,
        tool_name: str,
        arguments: Dict[str, Any],
        timeout: Optional[int] = None,
        trace_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        调用工具

        Args:
            server_id: Server ID
            tool_name: 工具名称
            arguments: 工具参数
            timeout: 超时时间（秒），默认使用配置值
            trace_id: 追踪 ID

        Returns:
            调用结果
        """
        if timeout is None:
            timeout = self._default_timeout

        if trace_id is None:
            trace_id = str(uuid.uuid4())

        # 记录开始时间
        start_time = datetime.now(timezone.utc)

        # 获取工具注册信息
        tool = await self.registry.get_tool_by_name(server_id, tool_name)
        if not tool:
            error_msg = f"Tool not found: {tool_name}"
            logger.error(error_msg, server_id=server_id, tool_name=tool_name)
            await self._log_call(
                server_id=server_id,
                tool_id=None,
                tool_name=tool_name,
                parameters=arguments,
                result=None,
                error_message=error_msg,
                status="error",
                latency_ms=0,
                trace_id=trace_id
            )
            return {
                "success": False,
                "error": error_msg,
                "trace_id": trace_id
            }

        # 参数校验
        validation_result = self._validate_arguments(tool.tool_schema, arguments)
        if not validation_result["valid"]:
            error_msg = f"Invalid arguments: {validation_result['error']}"
            logger.error(error_msg, server_id=server_id, tool_name=tool_name)
            await self._log_call(
                server_id=server_id,
                tool_id=tool.id,
                tool_name=tool_name,
                parameters=arguments,
                result=None,
                error_message=error_msg,
                status="error",
                latency_ms=0,
                trace_id=trace_id
            )
            return {
                "success": False,
                "error": error_msg,
                "trace_id": trace_id
            }

        # 获取 MCP 客户端
        try:
            result = await self.db.execute(
                select(MCPServerConfig).where(MCPServerConfig.id == server_id)
            )
            server = result.scalar_one_or_none()

            if not server:
                error_msg = f"Server not found: {server_id}"
                logger.error(error_msg, server_id=server_id)
                return {
                    "success": False,
                    "error": error_msg,
                    "trace_id": trace_id
                }

            pool = get_mcp_client_pool()
            config = {
                "transport_type": server.transport_type.value,
                "command": server.command,
                "url": server.url,
                "env_vars": server.env_vars,
                "auth_type": server.auth_type.value,
                "auth_config": server.auth_config
            }
            client = await pool.get_client(server_id, config)

        except Exception as e:
            error_msg = f"Failed to get MCP client: {str(e)}"
            logger.error(error_msg, server_id=server_id)
            await self._log_call(
                server_id=server_id,
                tool_id=tool.id,
                tool_name=tool_name,
                parameters=arguments,
                result=None,
                error_message=error_msg,
                status="error",
                latency_ms=0,
                trace_id=trace_id
            )
            return {
                "success": False,
                "error": error_msg,
                "trace_id": trace_id
            }

        # 执行工具调用
        try:
            result = await asyncio.wait_for(
                client.call_tool(tool_name, arguments),
                timeout=timeout
            )

            # 计算延迟
            latency_ms = int((datetime.now(timezone.utc) - start_time).total_seconds() * 1000)

            # 格式化结果
            formatted_result = self._format_result(result)

            # 记录成功调用
            await self._log_call(
                server_id=server_id,
                tool_id=tool.id,
                tool_name=tool_name,
                parameters=arguments,
                result=formatted_result,
                error_message=None,
                status="success",
                latency_ms=latency_ms,
                trace_id=trace_id
            )

            # 更新工具统计
            await self._update_tool_stats(tool.id, success=True, latency_ms=latency_ms)

            logger.info(
                "Tool call succeeded",
                server_id=server_id,
                tool_name=tool_name,
                latency_ms=latency_ms,
                trace_id=trace_id
            )

            return {
                "success": True,
                "result": formatted_result,
                "trace_id": trace_id,
                "latency_ms": latency_ms
            }

        except asyncio.TimeoutError:
            latency_ms = int((datetime.now(timezone.utc) - start_time).total_seconds() * 1000)
            error_msg = f"Tool call timeout after {timeout}s"

            await self._log_call(
                server_id=server_id,
                tool_id=tool.id,
                tool_name=tool_name,
                parameters=arguments,
                result=None,
                error_message=error_msg,
                status="timeout",
                latency_ms=latency_ms,
                trace_id=trace_id
            )

            await self._update_tool_stats(tool.id, success=False, latency_ms=latency_ms)

            logger.error(
                "Tool call timeout",
                server_id=server_id,
                tool_name=tool_name,
                timeout=timeout,
                trace_id=trace_id
            )

            return {
                "success": False,
                "error": error_msg,
                "trace_id=trace_id": trace_id
            }

        except Exception as e:
            latency_ms = int((datetime.now(timezone.utc) - start_time).total_seconds() * 1000)
            error_msg = f"Tool call failed: {str(e)}"

            await self._log_call(
                server_id=server_id,
                tool_id=tool.id,
                tool_name=tool_name,
                parameters=arguments,
                result=None,
                error_message=error_msg,
                status="error",
                latency_ms=latency_ms,
                trace_id=trace_id
            )

            await self._update_tool_stats(tool.id, success=False, latency_ms=latency_ms)

            logger.error(
                "Tool call failed",
                server_id=server_id,
                tool_name=tool_name,
                error=str(e),
                trace_id=trace_id
            )

            return {
                "success": False,
                "error": error_msg,
                "trace_id": trace_id
            }

    def _validate_arguments(self, schema: Dict[str, Any], arguments: Dict[str, Any]) -> Dict[str, Any]:
        """
        参数校验

        Args:
            schema: 工具 Schema
            arguments: 参数

        Returns:
            校验结果
        """
        # TODO: 实现完整的 JSON Schema 校验
        # 这里使用简化版本，实际应该使用 jsonschema 库

        if not schema:
            return {"valid": True, "error": None}

        # 检查必需参数
        properties = schema.get("properties", {})
        required = schema.get("required", [])

        for req in required:
            if req not in arguments:
                return {
                    "valid": False,
                    "error": f"Missing required parameter: {req}"
                }

        # 检查参数类型
        for param_name, param_value in arguments.items():
            if param_name not in properties:
                return {
                    "valid": False,
                    "error": f"Unknown parameter: {param_name}"
                }

            param_schema = properties[param_name]
            param_type = param_schema.get("type")

            if param_type == "string" and not isinstance(param_value, str):
                return {
                    "valid": False,
                    "error": f"Parameter {param_name} must be string"
                }
            elif param_type == "number" and not isinstance(param_value, (int, float)):
                return {
                    "valid": False,
                    "error": f"Parameter {param_name} must be number"
                }
            elif param_type == "integer" and not isinstance(param_value, int):
                return {
                    "valid": False,
                    "error": f"Parameter {param_name} must be integer"
                }
            elif param_type == "boolean" and not isinstance(param_value, bool):
                return {
                    "valid": False,
                    "error": f"Parameter {param_name} must be boolean"
                }
            elif param_type == "array" and not isinstance(param_value, list):
                return {
                    "valid": False,
                    "error": f"Parameter {param_name} must be array"
                }
            elif param_type == "object" and not isinstance(param_value, dict):
                return {
                    "valid": False,
                    "error": f"Parameter {param_name} must be object"
                }

        return {"valid": True, "error": None}

    def _format_result(self, result: Dict[str, Any]) -> Dict[str, Any]:
        """
        格式化结果

        Args:
            result: 原始结果

        Returns:
            格式化后的结果
        """
        # TODO: 实现结果格式化
        # 这里直接返回原始结果，实际可以根据需要格式化
        return result

    async def _log_call(
        self,
        server_id: int,
        tool_id: Optional[int],
        tool_name: str,
        parameters: Dict[str, Any],
        result: Optional[Dict[str, Any]],
        error_message: Optional[str],
        status: str,
        latency_ms: int,
        trace_id: str
    ):
        """
        记录调用日志

        Args:
            server_id: Server ID
            tool_id: 工具 ID
            tool_name: 工具名称
            parameters: 参数
            result: 结果
            error_message: 错误信息
            status: 状态
            latency_ms: 延迟
            trace_id: 追踪 ID
        """
        try:
            log = MCPToolCallLog(
                server_id=server_id,
                tool_id=tool_id,
                tool_name=tool_name,
                parameters=parameters,
                result=result,
                error_message=error_message,
                status=status,
                latency_ms=latency_ms,
                trace_id=trace_id
            )
            self.db.add(log)
            await self.db.commit()
        except Exception as e:
            logger.error("Failed to log tool call", error=str(e))

    async def _update_tool_stats(self, tool_id: int, success: bool, latency_ms: int):
        """
        更新工具统计

        Args:
            tool_id: 工具 ID
            success: 是否成功
            latency_ms: 延迟
        """
        try:
            result = await self.db.execute(
                select(MCPToolRegistration).where(MCPToolRegistration.id == tool_id)
            )
            tool = result.scalar_one_or_none()

            if tool:
                tool.call_count += 1
                if success:
                    tool.success_count += 1
                else:
                    tool.error_count += 1

                # 更新平均延迟
                if tool.avg_latency_ms is None:
                    tool.avg_latency_ms = latency_ms
                else:
                    tool.avg_latency_ms = int(
                        (tool.avg_latency_ms * (tool.call_count - 1) + latency_ms) / tool.call_count
                    )

                await self.db.commit()
        except Exception as e:
            logger.error("Failed to update tool stats", error=str(e))
