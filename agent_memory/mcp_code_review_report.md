# Phase 10 MCP 代码审查报告

## 审查日期
2026-07-07

## 参考实现
- `references/agent-service-toolkit/src/agents/github_mcp_agent/github_mcp_agent.py`
- 使用 `langchain_mcp_adapters` 库的标准实现

## 审查发现

### 🔴 高优先级问题

#### 1. MCP Client 实现不符合标准
**问题描述**：
- 当前实现为自定义框架，未使用 `langchain_mcp_adapters` 库
- 所有传输协议（StdIO/HTTP/SSE）均为 TODO，实际不可用
- 与 MCP 标准协议不兼容

**参考实现**：
```python
from langchain_mcp_adapters.client import MultiServerMCPClient
from langchain_mcp_adapters.sessions import Connection, StreamableHttpConnection

connections: dict[str, Connection] = {
    "github": StreamableHttpConnection(
        transport="streamable_http",
        url=settings.MCP_GITHUB_SERVER_URL,
        headers={"Authorization": f"Bearer {github_pat}"},
    )
}
mcp_client = MultiServerMCPClient(connections)
tools = await mcp_client.get_tools()
```

**当前实现**：
```python
class MCPClient:
    async def _connect_http(self) -> bool:
        # TODO: 实现 HTTP 连接
        logger.info("HTTP connection not yet implemented")
        return False
```

**修复建议**：
- 引入 `langchain-mcp-adapters` 依赖
- 使用 `MultiServerMCPClient` 替代自定义实现
- 使用 `StreamableHttpConnection`、`StdIOConnection` 等标准连接类
- 返回 LangChain `BaseTool` 对象而非字典

#### 2. 连接配置格式不兼容
**问题描述**：
- 当前配置格式不兼容 MCP 标准
- 缺少标准字段如 `transport`、`headers`、`auth`

**参考配置**：
```python
Connection(
    transport="streamable_http",
    url="https://api.githubcopilot.com/mcp/",
    headers={"Authorization": f"Bearer {token}"}
)
```

**当前配置**：
```python
config = {
    "transport_type": server.transport_type.value,
    "command": server.command,
    "url": server.url,
    "env_vars": server.env_vars
}
```

**修复建议**：
- 更新数据模型，添加 `headers`、`auth` 字段
- 支持标准 Connection 配置格式
- 添加认证信息存储（PAT、API Key）

#### 3. 工具 Schema 字段名不一致
**问题描述**：
- MCP 标准使用 `inputSchema`，当前实现混用
- 工具注册时字段映射可能出错

**参考标准**：
```python
{
    "name": "tool_name",
    "description": "tool description",
    "inputSchema": {...}  # 标准字段名
}
```

**当前实现**：
```python
registration.tool_schema = tool.get("inputSchema", {})  # 正确
# 但在其他地方可能混用 schema/inputSchema
```

**修复建议**：
- 统一使用 `inputSchema` 字段名
- 添加字段映射验证

### 🟡 中优先级问题

#### 4. 数据模型缺少认证信息
**问题描述**：
- `MCPServerConfig` 缺少认证相关字段
- 无法存储 PAT、API Key 等敏感信息

**修复建议**：
- 添加 `auth_type` 字段（bearer_token、api_key、basic_auth）
- 添加 `auth_config` JSON 字段存储认证配置
- 考虑使用加密存储敏感信息

#### 5. 工具调用缺少标准错误处理
**问题描述**：
- 错误处理为自定义格式，不符合 MCP 标准
- 缺少标准错误码和错误消息格式

**修复建议**：
- 使用 MCP 标准错误格式
- 添加工具调用重试机制
- 改进错误分类（超时、权限、参数错误等）

#### 6. 健康检查逻辑过于简单
**问题描述**：
```python
return len(tools) >= 0  # 总是返回 True
```

**修复建议**：
- 检查工具列表非空
- 尝试调用一个简单工具验证连通性
- 添加响应时间阈值检查

### 🟢 低优先级问题

#### 7. 缓存机制可优化
**问题描述**：
- 缓存 TTL 固定为 30 分钟，不可配置
- 缓存失效策略简单

**修复建议**：
- TTL 配置化
- 添加 LRU 缓存策略
- 支持手动刷新缓存

#### 8. 日志记录可改进
**问题描述**：
- 部分关键操作缺少详细日志
- 缺少调试级别的日志

**修复建议**：
- 添加请求/响应日志
- 添加性能指标日志
- 支持日志级别配置

## 修复优先级

### P0（立即修复）
1. 引入 `langchain-mcp-adapters` 库
2. 重构 MCP Client 使用标准实现
3. 更新连接配置格式

### P1（高优先级）
4. 添加认证信息字段
5. 统一工具 Schema 字段名
6. 改进健康检查逻辑

### P2（中优先级）
7. 标准化错误处理
8. 优化缓存机制
9. 改进日志记录

## 建议的重构方案

### 方案 A：完全采用 langchain-mcp-adapters（推荐）
- 优点：完全兼容 MCP 标准，减少维护成本
- 缺点：需要较大重构
- 工作量：2-3 天

### 方案 B：自定义实现兼容 MCP 标准
- 优点：保持当前架构，灵活性高
- 缺点：维护成本高，可能存在兼容性问题
- 工作量：3-5 天

### 方案 C：混合方案
- 优点：渐进式迁移，风险较低
- 缺点：架构复杂
- 工作量：4-6 天

## 推荐行动

1. **立即**：添加 `langchain-mcp-adapters` 到依赖
2. **本周**：重构 MCP Client 使用标准实现
3. **下周**：更新数据模型和 API
4. **后续**：优化缓存、日志等非核心功能

## 验收标准

- [ ] 使用 `langchain-mcp-adapters` 成功连接 GitHub MCP Server
- [ ] 工具列表获取正常
- [ ] 工具调用正常
- [ ] 错误处理符合 MCP 标准
- [ ] 所有单元测试通过
