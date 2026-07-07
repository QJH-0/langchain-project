# 变更日志

## Phase 10: MCP 集成层 (2026-07-07)

### 新增功能
- MCP 集成层完整实现，支持外部 MCP Server 连接和工具调用
- 内置 MCP Server 示例（天气查询、股票数据）
- FastAPI-MCP 集成，将平台 API 暴露为 MCP Tools

### 新增文件
- `src/wxai/models/mcp.py` - MCP 相关数据模型
- `src/wxai/schemas/mcp.py` - MCP 相关数据模式
- `src/wxai/services/mcp_client.py` - MCP 客户端实现
- `src/wxai/services/mcp_tool_registry.py` - 工具注册服务
- `src/wxai/services/mcp_tool_executor.py` - 工具调用服务
- `src/wxai/services/mcp_server_manager.py` - Server 管理服务
- `src/wxai/services/builtin_mcp_servers.py` - 内置 MCP Server 示例
- `src/wxai/services/fastapi_mcp_server.py` - FastAPI-MCP 集成
- `src/wxai/api/v1/mcp.py` - MCP API 路由
- `alembic/versions/20260707_1500_009_add_mcp_models.py` - 数据库迁移
- `alembic/versions/20260707_1600_010_add_mcp_auth_fields.py` - 添加认证字段迁移
- `tests/test_mcp_client.py` - MCP 客户端单元测试
- `tests/test_mcp_server_manager.py` - Server 管理器单元测试

### 修改文件
- `src/wxai/models/__init__.py` - 导入 MCP 模型
- `src/wxai/schemas/__init__.py` - 导入 MCP schemas
- `src/wxai/api/v1/__init__.py` - 注册 MCP 路由
- `agent_memory/progress.md` - 更新进度记录
- `pyproject.toml` - 添加 langchain-mcp-adapters 依赖

### 技术实现
- 使用 langchain-mcp-adapters 标准库实现 MCP 客户端
- 支持多种传输方式（StdIO、HTTP、SSE）
- 支持多种认证方式（Bearer Token、API Key、Basic Auth）
- 工具自动发现和缓存机制
- 健康检查和自动重连
- 调用日志完整记录（参数、结果、耗时、错误）
- 参数校验和超时控制
- 连接池管理

### 代码审查修复 (2026-07-07)
- 引入 langchain-mcp-adapters 库替代自定义实现
- 添加认证信息字段（auth_type、auth_config）
- 重构 MCP Client 使用标准 Connection 配置
- 统一工具 Schema 字段名为 inputSchema
- 改进健康检查逻辑（检查工具列表非空）
- 标准化错误处理（timeout、tool_not_found、call_failed）
- 更新所有服务和 API 适配新的配置格式
- 更新单元测试适配新的 MCP Client 实现

### 待完善
- 内置 Server 的真实 API 调用（当前为模拟数据）
- FastAPI 路由的实际调用逻辑（当前为框架）

## Phase 9: 搜索与 AI 对话 (2026-07-07)

### 代码审查修复 (2026-07-07)
- 集成 LangChain 实现 AI 服务（OpenAI、Anthropic）
- 使用 AI 模型进行内容审核（替代关键词过滤）
- 使用 LangGraph 编排对话流程（安全检查、搜索、对话节点）
- 添加数据库持久化层到额度管理（Redis 缓存 + 数据库）
- 实现对话上下文压缩策略（消息数量和 token 限制）
- 创建 RAG 对话服务（rag_chat_service.py）

### 新增文件
- `src/wxai/services/rag_chat_service.py` - LangGraph 编排的 RAG 对话服务
- `src/wxai/models/quota.py` - 额度使用记录模型
- `alembic/versions/20260707_1700_011_add_quota_usage.py` - 额度表迁移

### 修改文件
- `src/wxai/services/ai_service.py` - 使用 LangChain 集成真实 AI 模型
- `src/wxai/services/chat_service.py` - 额度管理添加数据库持久化
- `src/wxai/models/__init__.py` - 导入 QuotaUsage 模型
- `tests/test_chat_service.py` - 更新测试适配新的 QuotaManager

### 技术实现
- AI 服务支持 OpenAI 和 Anthropic 模型
- 内容审核使用 AI 模型 + 关键词过滤降级
- LangGraph 流程：安全检查 → 搜索 → 对话
- 上下文压缩：限制消息数量（10条）和 token 数量（4000）
- 额度管理：Redis 缓存 + 数据库持久化双写
