# 问题与风险记录

## 已知问题

### Phase 13 端到端集成代码审查发现的问题 (2026-07-08)

#### 高优先级问题
1. ~~**工作流引擎缺少 DatabaseType 导入**~~ ✅ 已修复
   - **位置**：`src/wxai/services/workflow_engine.py`
   - **问题**：第 87 行使用了 `DatabaseType.POSTGRES` 但未导入该类型
   - **修复**：已添加 `from wxai.core.config import DatabaseType`

2. ~~**工作流模型导入路径错误**~~ ✅ 已修复
   - **位置**：`src/wxai/models/workflow.py`
   - **问题**：第 9 行导入路径为 `from src.wxai.db.session import Base`，应为 `from wxai.db.session import Base`
   - **修复**：已修正导入路径

3. ~~**AI 服务缺少 DEFAULT_MODEL 配置**~~ ✅ 已修复
   - **位置**：`src/wxai/services/ai_service.py`
   - **问题**：第 32 行使用了 `settings.DEFAULT_MODEL` 但配置文件中未定义该字段
   - **修复**：已在 `config.py` 中添加 `DEFAULT_MODEL` 配置项

4. ~~**默认 SECRET_KEY 不安全**~~ ✅ 已修复
   - **位置**：`src/wxai/core/config.py`
   - **问题**：第 82 行使用硬编码的默认密钥 `your-secret-key-change-in-production`
   - **风险**：生产环境使用默认密钥会导致严重安全漏洞
   - **修复**：已移除默认值，使用 `Field(...)` 强制要求环境变量

5. ~~**缺少统一的 API 响应格式包装**~~ ✅ 已修复
   - **位置**：`src/wxai/api/v1/` 各路由文件
   - **问题**：API 响应格式不统一，缺少统一的成功/失败响应包装
   - **参考项目**：fastapi-admin 使用统一的响应包装器
   - **修复**：已实现 `core/response.py` 统一响应格式

6. ~~**缺少请求限流机制**~~ ✅ 已修复
   - **位置**：全局
   - **问题**：API 端点没有限流保护，容易受到 DDoS 攻击
   - **修复**：已实现 `core/rate_limit.py` 基于 Redis 的请求限流中间件

#### 中优先级问题
7. ~~**Redis 连接池管理不够完善**~~ ✅ 已修复
   - **位置**：`src/wxai/core/config.py`
   - **问题**：全局 Redis 连接池缺少优雅关闭机制
   - **修复**：已在 `app.py` 的 lifespan 中添加 `close_redis_pool()` 调用

8. ~~**ES 重试机制可以优化**~~ ✅ 已修复
   - **位置**：`src/wxai/services/search_service.py`
   - **问题**：重试装饰器缺少熔断机制，可能导致雪崩
   - **修复**：已实现 `core/circuit_breaker.py` 熔断器，并应用到 ES 搜索方法

9. ~~**数据库查询缺少缓存**~~ ✅ 已修复
   - **位置**：多个服务文件
   - **问题**：频繁查询的数据（如用户权限、配置）没有缓存
   - **修复**：已实现 `core/cache.py` 数据库查询缓存工具

10. ~~**缺少 CSRF 保护**~~ ✅ 已修复
    - **位置**：全局
    - **问题**：表单提交没有 CSRF 保护
    - **修复**：已实现 `core/csrf.py` CSRF 保护中间件

#### 低优先级问题
11. ~~**日志记录不够详细**~~ ✅ 已修复
    - **位置**：多个服务文件
    - **问题**：关键操作缺少详细的日志记录
    - **修复**：已实现 `core/logging.py`，添加 trace_id 传播和增强日志记录

12. ~~**缺少性能监控指标**~~ ✅ 已修复
    - **位置**：全局
    - **问题**：缺少详细的性能指标收集
    - **修复**：已实现 `core/metrics.py`，添加详细的 Prometheus 指标

## 潜在风险

### 安全风险
1. **API Key 泄露风险**：配置文件中的敏感信息可能被意外提交到版本控制
2. **SQL 注入风险**：虽然使用了 ORM，但仍需注意动态查询的安全性
3. **XSS 风险**：用户生成的内容需要严格的转义处理

### 性能风险
1. **数据库连接池耗尽**：高并发情况下可能导致连接池耗尽
2. **ES 查询性能**：复杂的混合搜索查询可能响应较慢
3. **内存泄漏**：全局单例可能导致内存泄漏

### 运维风险
1. **依赖版本冲突**：多个 AI 库可能存在版本冲突
2. **数据库迁移风险**：缺少数据迁移的回滚机制
3. **监控盲区**：某些关键指标未被监控

## 已修复问题

### Phase 11/12 前端代码审查修复 (2026-07-08)
- 修复认证存储方式，使用 js-cookie 替代 localStorage
- 实现前端消息提示工具，自定义 toast 组件
- 添加路由切换进度提示，集成 NProgress
- 添加通用文件下载方法，支持 loading 和错误处理
- 补充 ruoyi 工具函数，添加日期格式化、树形结构等常用函数
