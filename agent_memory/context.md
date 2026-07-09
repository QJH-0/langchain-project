# 项目上下文

## 项目信息
- **项目名称**: WXAI 智能内容平台
- **项目描述**: 基于 LangGraph 的多代理新闻聚合系统，支持内容爬取、AI 文章生成、内容管理、MCP 集成等功能（微信公众号发布功能暂时停用）
- **技术栈**: FastAPI + LangGraph + PostgreSQL + Redis + Elasticsearch + MinIO
- **开发周期**: 14-15 周（3.5 个月）

## 项目结构
```
langchain-project/
├── src/wxai/           # 主应用代码
├── tests/              # 测试代码
├── alembic/            # 数据库迁移
├── docker-compose.yml  # Docker 编排
├── pyproject.toml      # 项目依赖配置
└── agent_memory/       # 项目记忆
```

## 核心依赖
- **Web框架**: FastAPI 0.104+
- **数据库**: SQLAlchemy 2.0 + asyncpg + Alembic
- **缓存**: Redis 7
- **搜索引擎**: Elasticsearch 8.19
- **对象存储**: MinIO
- **AI框架**: LangGraph + LangChain
- **任务队列**: Celery + Flower
- **配置管理**: Pydantic Settings v2
- **日志**: structlog
- **测试**: pytest + pytest-cov

## 开发原则
1. **阶段独立性**: 每个阶段交付时必须能独立启动并通过验收测试
2. **参考项目选择性借鉴**: 每个阶段开发前必须先查看 `references/` 目录中的相关参考项目，但不能全盘照搬，需根据本项目实际需求和技术栈选择性地参考和借鉴
3. **接口契约先行**: 阶段间通过 REST API / 消息队列交互
4. **测试先行**: 每阶段开发完成后必须先完成测试再提交
5. **最小改动**: 不做无关重构，不扩大改动范围
6. **文档同步**: 代码变更时同步更新相关文档

## 当前开发阶段
- **阶段**: 前后端集成修复
- **状态**: 已完成 ✅
- **目标**: 修复 API 文档、移除微信发布功能、实现 MCP JSON 配置导入、补全前后端所有功能、插入假数据、确保前后端交互正常
- **最新更新**: 2026-07-09 修复前台 API 类型与后端响应格式对齐，后台管理所有视图替换为真实 API 调用，实现系统设置页面

## 已完成阶段
- Phase 1: 基础架构脚手架 ✅
- Phase 2: 用户认证与权限 ✅
- Phase 3: 文件存储服务 ✅
- Phase 4: 内容管理核心 ✅
- Phase 5: 新闻采集引擎 ✅
- Phase 6: AI 处理引擎 ✅
- Phase 7: 微信发布 SDK ✅
- Phase 8: 工作流编排引擎 ✅
- Phase 9: 搜索与 AI 对话 ✅
- Phase 10: MCP 集成层 ✅

## 待完成阶段
- Phase 11: 前台前端（当前）
- Phase 12: 后台管理前端
- Phase 13: 端到端集成与部署
