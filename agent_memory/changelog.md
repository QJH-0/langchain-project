# 变更历史

## 2026-07-03
- 创建项目agent_memory目录结构
- 创建context.md、progress.md、bugs.md、changelog.md模板文件
- 开始Phase 1：基础架构脚手架开发
- 完成Phase 1：基础架构脚手架
  - 项目结构初始化（src/wxai/目录结构、pyproject.toml、alembic/迁移目录）
  - Docker Compose编排（PostgreSQL 16 + Redis 7 + Elasticsearch 8.19 + MinIO + Flower）
  - 配置管理系统（Pydantic Settings分层配置、.env.example）
  - 数据库连接层（SQLAlchemy 2.0 + asyncpg、连接池配置、Alembic初始化）
  - 核心中间件（CORS、请求ID注入、结构化日志、全局异常处理）
  - 健康检查端点（/health、/ready、/metrics）
  - API响应规范（统一成功/失败响应包装、trace_id传播、Pydantic v2校验）
  - 测试与验证（单元测试、集成测试、健康检查）
- 完成Phase 2：用户认证与权限
  - 用户模型（SQLAlchemy 2.0 Mapped语法，bcrypt哈希）
  - JWT认证（Access Token 15min + Refresh Token 7天轮换机制）
  - 注册/登录API（/api/v1/auth/register, /login, /refresh, /logout）
  - RBAC权限模型（Role、Permission、RolePermission关联表）
  - 权限中间件（FastAPI Depends装饰器，支持@require_permissions）
  - 安全加固（登录失败限流、密码强度校验）
  - 用户管理API（CRUD、角色分配、账户启停）
  - 数据库迁移文件（用户和角色表）
  - 测试与验证（单元测试、集成测试）
- 创建references参考文件夹，克隆9个推荐项目
- 修改开发计划，添加"参考项目原则（强制要求）"
- 更新agent_memory/context.md，添加参考项目强制要求
