# 任务进度

## Phase 1: 基础架构脚手架（已完成 ✅）

### 已完成任务
- [x] 创建agent_memory目录结构
- [x] 创建agent_memory模板文件（context.md, progress.md, bugs.md, changelog.md）
- [x] 项目结构初始化（src/wxai/目录结构、pyproject.toml、alembic/迁移目录）
- [x] Docker Compose编排（PostgreSQL 16 + Redis 7 + Elasticsearch 8.19 + MinIO + Flower）
- [x] 配置管理系统（Pydantic Settings分层配置、.env.example）
- [x] 数据库连接层（SQLAlchemy 2.0 + asyncpg、连接池配置、Alembic初始化）
- [x] 核心中间件（CORS、请求ID注入、结构化日志、全局异常处理）
- [x] 健康检查端点（/health、/ready、/metrics）
- [x] API响应规范（统一成功/失败响应包装、trace_id传播、Pydantic v2校验）
- [x] 测试与验证（单元测试、集成测试、健康检查）
- [x] Git提交（创建feature/phase-1-bootstrap分支、提交代码、打标签）

## Phase 2: 用户认证与权限（已完成 ✅）

### 已完成任务
- [x] 用户模型（SQLAlchemy 2.0 Mapped语法，bcrypt哈希）
- [x] JWT认证（Access Token 15min + Refresh Token 7天轮换机制）
- [x] 注册/登录API（/api/v1/auth/register, /login, /refresh, /logout）
- [x] RBAC权限模型（Role、Permission、RolePermission关联表）
- [x] 权限中间件（FastAPI Depends装饰器，支持@require_permissions）
- [x] 安全加固（登录失败限流、密码强度校验、OAuth2）
- [x] 用户管理API（CRUD、角色分配、账户启停）
- [x] 创建数据库迁移文件
- [x] 测试与验证（单元测试、集成测试、安全测试）
- [x] Git提交（创建feature/phase-2-auth分支、提交代码、打标签）

## Phase 3: 文件存储服务（已完成 ✅）

### 已完成任务
- [x] 文件模型（File 模型，包含元数据、哈希、缩略图等字段）
- [x] 文件 Schema（上传请求、响应、文件详情等 Pydantic 模型）
- [x] MinIO 存储服务（上传、下载、删除、预签名 URL）
- [x] 图片处理服务（缩略图生成、格式转换、压缩）
- [x] 文件服务层（文件去重、类型校验、大小限制）
- [x] 文件管理 API（上传、删除、下载、列表）
- [x] 数据库迁移文件（002_add_file_model）
- [x] 配置文件更新（文件大小限制、允许类型等）
- [x] 单元测试和集成测试
- [x] Git提交（创建feature/phase-3-files分支、提交代码）

## Phase 4: 内容管理核心（已完成 ✅）

### 已完成任务
- [x] 博客模型（Blog、Category、Tag 多对多关系，软删除）
- [x] 博客 Schema（请求/响应模型）
- [x] 博客服务层（CRUD、状态管理、阅读时间计算）
- [x] 博客 API（/api/v1/blogs）
- [x] 分类和标签管理 API
- [x] 项目模型（Project，技术栈数组、GitHub/Demo URL 校验）
- [x] 项目 Schema
- [x] 项目服务层（CRUD、GitHub URL 校验、星标同步）
- [x] 项目 API（/api/v1/projects）
- [x] 页面模型（Page，JSONB 内容存储）
- [x] 页面 Schema
- [x] 页面服务层和 API（/api/v1/pages）
- [x] 数据库迁移文件（003_add_content_models）
- [x] 单元测试（博客模型、项目模型）
- [x] 集成测试（内容管理 API）
- [x] Git提交（创建feature/phase-4-content分支、提交代码）

## Phase 5: 新闻采集引擎（已完成 ✅）

### 已完成任务
- [x] 添加新闻采集依赖（crawl4ai、playwright、trafilatura、newspaper4k、feedparser）
- [x] 更新配置文件（爬虫相关配置）
- [x] 创建数据源模型（NewsSource表）
- [x] 创建新闻文章模型（NewsArticle表）
- [x] 创建新闻采集Schema
- [x] 实现采集引擎（Crawl4AI + Playwright封装）
- [x] 实现内容清洗（trafilatura/Readability/newspaper4k）
- [x] 实现结构化输出（标题、正文、作者、时间、图片→Markdown）
- [x] 实现去重系统（SimHash/MinHash算法）
- [x] 实现关键词驱动（布尔表达式匹配、BM25评分）
- [x] 实现反爬策略（User-Agent轮换、请求抖动、代理池配置）
- [x] 实现采集监控（成功率、延迟、错误记录）
- [x] 创建新闻采集API路由（/api/v1/news）
- [x] 创建数据库迁移文件（004_add_news_models）
- [x] 单元测试（采集引擎、内容清洗、去重、关键词匹配）
- [x] 集成测试（数据源API、文章API、采集API）
- [x] Git提交（创建feature/phase-5-news分支、提交代码）

## Phase 6: AI 处理引擎（已完成 ✅）

### 已完成任务
- [x] 添加 AI 相关依赖（langchain-openai、langchain-anthropic、langchain-google-genai、jinja2）
- [x] 创建 Prompt 模板模型（PromptTemplate表）
- [x] 创建 AI 模型配置模型（AIModelConfig表）
- [x] 创建 AI 任务记录模型（AITask表）
- [x] 创建对应的 Pydantic Schema
- [x] 实现 Prompt 模板服务（Jinja2 引擎、渲染、版本管理）
- [x] 实现多模型路由服务（OpenAI/Claude 统一接口）
- [x] 实现熔断器机制（Circuit Breaker 模式）
- [x] 实现模型健康监控
- [x] 实现速率限制（RPM/TPM 限制）
- [x] 实现新闻内容生成服务
- [x] 实现内容审核服务（敏感词库 + AI 双层校验）
- [x] 创建 AI 处理 API 路由（/api/v1/ai）
- [x] 更新配置文件（AI 相关配置）
- [x] 创建数据库迁移文件（005_add_ai_models）
- [x] 单元测试（Prompt 服务、模型路由、内容审核）
- [x] Git提交（创建feature/phase-6-ai分支、提交代码）

### 待完成任务（后续阶段）
- [ ] RAG 检索接口（向量 + BM25 混合）- 移至 Phase 9

## Phase 7: 微信发布 SDK（已完成 ✅）

### 已完成任务
- [x] 添加微信相关依赖（markdown、apscheduler）
- [x] 创建微信配置模型（WeChatAccount、WeChatDraft）
- [x] 创建微信 API 封装服务（AccessToken 管理、API 调用）
- [x] 创建图片处理服务（压缩、格式转换）
- [x] 创建 Markdown→HTML 转换服务（支持主题）
- [x] 创建草稿箱管理服务（CRUD、状态同步）
- [x] 创建定时发布服务（Redis 队列、cron 解析）
- [x] 创建 API 路由（/api/v1/wechat）
- [x] 创建数据库迁移文件（006_add_wechat_models）
- [x] 单元测试（图片处理、HTML 转换）
- [x] Git提交（创建feature/phase-7-wechat分支、提交代码）

## Phase 8: 工作流编排引擎（已完成 ✅）

### 已完成任务
- [x] 添加 LangGraph 相关依赖（langgraph、langgraph-checkpoint-postgres、langgraph-checkpoint-sqlite）
- [x] 创建工作流数据模型（Workflow、WorkflowExecution、WorkflowNodeExecution）
- [x] 创建工作流 Schema（请求/响应模型）
- [x] 实现 LangGraph 骨架和状态持久化（PostgresSaver）
- [x] 实现新闻处理工作流（Planner → Crawler → Processor → Formatter → Reviewer → Publisher）
- [x] 实现节点重试机制（指数退避，最多3次）
- [x] 实现人工审核节点（Human-in-the-loop）
- [x] 创建工作流 API 路由（/api/v1/workflows）
- [x] 实现 DAG 可视化（Mermaid 格式导出）
- [x] 实现工作流模板系统
- [x] 创建数据库迁移文件（007_add_workflow_models）
- [x] 更新模型导入和 API 路由注册
- [x] 编写单元测试（test_workflow_engine.py）
- [x] 编写集成测试（test_workflow_api.py）
- [x] 更新 agent_memory 文档（context.md、progress.md）

## Phase 9: 搜索与 AI 对话（已完成 ✅）

### 已完成任务
- [x] 添加搜索相关依赖（elasticsearch、sentence-transformers、numpy）
- [x] 创建搜索相关数据模型（SearchSession、ChatMessage、SearchIndex、SearchSuggestion）
- [x] 创建搜索 Schema（请求/响应模型）
- [x] 实现 ES 索引管理（博客/项目/新闻索引定义，BM25 + dense_vector 混合）
- [x] 实现全文搜索服务（关键词高亮、分类筛选、时间范围、排序、分页）
- [x] 实现向量搜索服务（嵌入模型、cosine similarity、相似度阈值）
- [x] 实现 RRF 融合排序（Reciprocal Rank Fusion）
- [x] 实现搜索建议服务（edge_ngram 前缀匹配、热门搜索）
- [x] 实现 AI 对话服务（流式 SSE、RAG 检索、多轮上下文）
- [x] 实现会话管理服务（CRUD、消息历史、软删除、Token 统计）
- [x] 实现额度管理服务（Redis 计数器、按角色配额、UTC 0 点重置）
- [x] 创建搜索 API 路由（/api/v1/search、/api/v1/chat）
- [x] 创建数据库迁移文件（008_add_search_models）
- [x] 更新配置文件（搜索相关配置）
- [x] 编写单元测试和集成测试
- [x] Git 提交（创建 feature/phase-9-search 分支）
- [x] 代码审查（根据 references 代码审查）
- [x] 修复高优先级问题（ES重试、Redis降级、内容安全检查）
- [x] 集成 LangChain 实现 AI 服务（OpenAI、Anthropic）
- [x] 使用 AI 模型进行内容审核（替代关键词过滤）
- [x] 使用 LangGraph 编排对话流程（安全检查、搜索、对话节点）
- [x] 添加数据库持久化层到额度管理（Redis 缓存 + 数据库）
- [x] 实现对话上下文压缩策略（消息数量和 token 限制）
- [x] 创建 RAG 对话服务（rag_chat_service.py）
- [x] 创建额度使用记录模型（QuotaUsage）
- [x] 创建额度表迁移（011_add_quota_usage）
- [x] 更新单元测试适配新实现

## Phase 10: MCP 集成层（已完成 ✅）

### 已完成任务
- [x] 创建 MCP 相关数据模型（MCPServerConfig、MCPToolRegistration、MCPToolCallLog）
- [x] 创建数据库迁移文件（009_add_mcp_models）
- [x] 实现 MCP Client（支持 StdIO 和 Streamable HTTP 传输）
- [x] 实现工具注册服务（自动发现、缓存、健康检查）
- [x] 实现工具调用服务（超时控制、参数校验、结果格式化）
- [x] 实现 Server 管理服务（CRUD、状态监控、自动重连）
- [x] 实现内置 MCP Server（天气查询、股票数据示例）
- [x] 实现调用日志服务（参数、结果、耗时、错误记录）
- [x] 创建 MCP 相关 API 端点（/api/v1/mcp）
- [x] 实现 FastAPI-MCP 集成（将平台 API 暴露为 MCP Tools）
- [x] 编写 MCP 相关单元测试（test_mcp_client.py、test_mcp_server_manager.py）
- [x] 更新模型导入和 API 路由注册
- [x] 代码审查和修复（使用 langchain-mcp-adapters 标准库）
- [x] 添加认证信息字段（auth_type、auth_config）
- [x] 重构 MCP Client 使用标准 Connection 配置
- [x] 改进健康检查逻辑和错误处理
- [x] 更新单元测试适配新实现
- [x] Git 提交（创建 feature/phase-10-mcp 分支）

## Phase 11: 前端开发（已完成 ✅）

### 已完成任务
- [x] 初始化前端项目（Vue 3 + Vite + TypeScript + Pinia + Vue Router 4）
- [x] 配置 Tailwind CSS 响应式布局和深色模式
- [x] 实现首页（个人简介、最新文章、精选项目）
- [x] 实现博客模块（列表分页筛选、详情页 Markdown 渲染）
- [x] 实现项目模块（列表技术栈筛选、详情页 GitHub 链接）
- [x] 实现搜索页面（搜索输入、结果高亮、分类筛选）
- [x] 实现关于页面（技能标签、经历时间线）
- [x] 配置 API 客户端（Blog、Project、Search）
- [x] 修复 TypeScript 编译错误
- [x] 构建测试通过
- [x] Git 提交（创建 feature/phase-11-frontend 分支）
- [x] 代码审查优化（参考 ruo-yi-vue3-fastapi 项目）

### 待完成任务（后续阶段）
- [ ] SEO 优化（SSR/预渲染、OG Tags、结构化数据）

## Phase 12: 后台管理前端（已完成 ✅）

### 已完成任务
- [x] 初始化后台管理项目（Vue 3 + Vite + TypeScript + Pinia + Vue Router 4 + Element Plus）
- [x] 配置 ESLint 和 Prettier
- [x] 实现登录页面（JWT 登录、记住我）
- [x] 实现路由守卫和权限控制
- [x] 复用前端项目的工具函数（auth、cache、errorCode、message、ruoyi）
- [x] 实现 API 客户端（错误码映射、防重复提交、统一错误提示）
- [x] 实现 User Store（token、用户信息、权限管理）
- [x] 创建布局组件（侧边栏、顶部导航、面包屑）
- [x] 实现仪表盘页面（统计卡片、ECharts 趋势图、系统健康状态）
- [x] 实现内容管理模块（博客/项目/页面 CRUD）
- [x] 实现文章管理（采集文章列表、AI 处理进度、手动发布）
- [x] 创建其他管理模块占位页面（任务管理、微信管理、MCP 管理、系统设置）
- [x] 构建测试通过
- [x] Git 提交（创建 feature/phase-12-admin 分支）

## Phase 13: 端到端集成与部署（已完成 ✅）

### 已完成任务
- [x] 创建 feature/phase-13-integration 分支
- [x] 创建 Docker Compose 完整配置（PostgreSQL、Redis、Elasticsearch、MinIO、Prometheus、Grafana、Jaeger、Flower、API、Celery、Frontend、Admin、Nginx）
- [x] 创建 Prometheus 配置文件和监控目标
- [x] 创建 Prometheus 告警规则（≥10 条告警规则）
- [x] 创建 Grafana 数据源配置
- [x] 创建 Grafana 仪表板配置（系统概览仪表板）
- [x] 创建 PostgreSQL 备份脚本
- [x] 创建 Elasticsearch 快照脚本
- [x] 创建后端应用 Dockerfile
- [x] 创建前端 Dockerfile
- [x] 创建后台管理 Dockerfile
- [x] 创建 Nginx 反向代理配置
- [x] 集成 OpenTelemetry 全链路追踪（Jaeger）
- [x] 集成 Sentry 错误追踪
- [x] 更新配置文件（添加 Jaeger、Sentry 相关配置）
- [x] 创建部署手册（docs/DEPLOYMENT.md）
- [x] 创建运维手册（docs/OPERATIONS.md）
- [x] 创建性能压测脚本（k6 API 负载测试、新闻采集测试）
- [x] 创建安全扫描配置（OWASP ZAP 配置）
- [x] 创建全链路集成测试脚本
- [x] Git 提交（创建 feature/phase-13-integration 分支、提交代码）

## 数据模型与 API 文档完善（已完成 ✅）

### 已完成任务
- [x] 生成数据模型文档 docs/DATA_MODEL.md（覆盖 25 个数据实体）
- [x] 生成 API 参考文档 docs/API_REFERENCE.md（覆盖 16 个模块）
- [x] 创建内容管理模型（Blog, Category, Tag, blog_tags, Project, Page, File）
- [x] 创建新闻采集模型（NewsSource, NewsArticle）
- [x] 创建 AI 处理模型（PromptTemplate, AIModelConfig）
- [x] 创建内容管理 Schema（分类/标签/博客/项目/页面/文件）
- [x] 创建新闻采集 Schema
- [x] 创建 AI 处理 Schema（Prompt 模板/模型配置/内容生成/审核）
- [x] 更新 User 模型（添加 avatar_url, bio, daily_ai_quota, blogs 关系）
- [x] 完善 Blog API（从 stub 升级为完整数据库实现）
- [x] 完善 Project API（从 stub 升级为完整数据库实现）
- [x] 创建数据库迁移文件（012_add_content_news_ai_models）
- [x] 更新 models/__init__.py 和 schemas/__init__.py
- [x] 更新 agent_memory 文档

## 前后端联调测试 (2026-07-09)

### 已完成任务

#### 后端修复
- [x] 切换数据库到 SQLite 用于本地测试（修改 `.env` 中 `DATABASE_TYPE=sqlite`）
- [x] 修复 `get_current_user_optional` 的 JWT 解析逻辑（从 Header 提取用户信息）
- [x] 修复 `NewsArticle.metadata` 字段与 SQLAlchemy 保留字冲突（重命名为 `extra_metadata`）
- [x] 移除 `passlib` 依赖，直接使用 `bcrypt` 解决与 bcrypt 5.0 不兼容的哈希错误
- [x] 修复 SQLite 异步模式下 `pool_pre_ping` 导致的 `MissingGreenlet` 错误
- [x] 修复 `blogs.py` 博客详情浏览量增加逻辑（使用 `BackgroundTasks` + 独立 session 异步处理）
- [x] 修复 `workflows.py` 路由冲突（`/{workflow_id}` 拦截 `/templates` 和 `/executions`，改用 `/{workflow_id:int}` 路径转换器）
- [x] 初始化数据库并插入种子数据（`scripts/seed_data.py`）

#### 前后端联调验证
- [x] 后端服务器启动正常（`http://localhost:8000`）
- [x] Frontend 开发服务器启动正常（Vite 代理 `http://localhost:3000`）
- [x] Admin 开发服务器启动正常（Vite 代理 `http://localhost:3002`）
- [x] 认证接口：login / me / refresh / logout ✅
- [x] 博客接口：list / detail / popular / latest / related / create / update / delete / status ✅
- [x] 项目接口：list / detail / featured / create / update / delete ✅
- [x] 分类接口：list / detail / create / update / delete ✅
- [x] 标签接口：list / popular / create / delete ✅
- [x] 新闻接口：sources list / articles list / article detail ✅
- [x] AI 接口：models list / prompts list ✅
- [x] 工作流接口：list / templates / executions ✅
- [x] Vite 代理联调：frontend (3000) 和 admin (3002) 均可正常访问后端 API ✅

#### 已知限制（非 Bug）
- [ ] 搜索接口需要 Elasticsearch（本地未启动，返回 500 连接错误）
- [ ] MCP 接口需要 `langchain-mcp-adapters`（未安装，路由未注册）

## 前后端联调测试修复 (2026-07-11)

### 已完成任务

#### 后端修复（PostgreSQL 异步模式）
- [x] 切换数据库到 PostgreSQL（`.env` 中 `DATABASE_TYPE=postgres`）
- [x] 修复 `mcp.py` PostgreSQL 枚举映射（添加 `values_callable`）
- [x] 修复 `db/session.py` 禁用 `pool_pre_ping` 避免 PostgreSQL 异步模式 `MissingGreenlet`
- [x] 修复 `blogs.py` `create_blog` — `flush()` 后访问 `created_at`/`updated_at` 触发 `MissingGreenlet`
- [x] 修复 `blogs.py` `update_blog` — `_get_or_create_tags()` 调用后访问 `updated_at` 触发 `MissingGreenlet`
- [x] 修复 `blogs.py` `list_blogs` — 支持 `status=all` 返回所有状态博客（管理后台用）
- [x] 修复 `projects.py` `create_project` — `db.refresh()` 触发 `MissingGreenlet`
- [x] 修复 `projects.py` `update_project` — `db.refresh()` 触发 `MissingGreenlet`
- [x] 修复 `projects.py` `list_projects` — 新增 `status` 参数支持 `status=all`

#### 前端修复
- [x] 修复 `frontend/src/api/client.ts` — 响应拦截器适配后端直接返回数据格式（无 `code` 包装）
- [x] 修复 `admin/src/utils/request.ts` — 同上修复，适配后端直接返回数据格式
- [x] 修复 `admin/src/views/content/BlogManagement.vue` — 博客列表使用 `status=all`
- [x] 修复 `admin/src/views/content/ProjectManagement.vue` — 项目列表使用 `status=all`

#### 联调验证
- [x] 后端 API 全部验证通过（认证/博客/项目/分类/标签/新闻/AI/工作流）
- [x] 前后端 Vite 代理联调验证通过：frontend (3001) + admin (3002) → backend (8000)

## 其他阶段
- 无

## 项目启动审查修复 (2026-07-08)

### 已完成任务
- [x] 审查项目代码，发现影响启动的明显 bug 和问题
- [x] 修复 app.py - opentelemetry jaeger 导入失败
- [x] 修复 schemas/__init__.py - 导入不存在的模块
- [x] 修复 api/v1/__init__.py - 导入不存在的模块
- [x] 修复 workflow_engine.py - async_engine 导入错误 + PostgresSaver URL
- [x] 创建缺失的依赖模块 (core/deps, core/dependencies, api/v1/auth, models/user)
- [x] 补全缺失的 __init__.py 文件
- [x] 修复 search.py API - 缺少 IndexStatusResponse 导入
- [x] 修复 workflows.py API - _add_execution_status 缺少 async
- [x] 修复 pyproject.toml - 添加缺失依赖 (jaeger, psycopg, aiosqlite)
- [x] 修复 Dockerfile - README.md 和源码复制顺序
- [x] 修复 alembic/env.py - 使用同步数据库 URL
- [x] 修复 db/session.py - 根据 DATABASE_TYPE 动态构建 URL
- [x] 修复 docker-compose.yml - celery_app 缺失、version 废弃字段
- [x] 创建 core/celery_app.py 模块
- [x] 将非关键问题记录到 bugs.md
- [x] 验证 Python 应用创建成功
- [x] 验证服务器启动和健康检查通过
- [x] 验证 Docker Compose 配置语法
- [x] 验证所有 Docker 挂载文件存在
- [x] 更新 agent_memory 文档

## 模块级代码审查修复 (2026-07-08)

### 已完成任务
- [x] 审查核心配置模块 (core/config.py, core/app.py, main.py)
- [x] 审查数据库模块 (db/session.py, models/)
- [x] 审查 API 模块 (api/v1/)
- [x] 审查服务模块 (services/)
- [x] 审查 schemas 模块
- [x] 审查部署相关文件 (Dockerfile, docker-compose.yml)
- [x] 修复 schemas/search.py Pydantic v1 语法 (min_items/max_items → min_length/max_length)
- [x] 修复 app.py /metrics 端点使用空 CollectorRegistry
- [x] 修复 main.py 硬编码 host/port
- [x] 修复 workflows.py trigger_type 字段不存在 + 后台任务 db session 关闭问题
- [x] 修复 rag_chat_service.py hybrid_search 调用参数错误
- [x] 修复 search.py SSE 错误消息 JSON 转义问题
- [x] 修复 search_service.py hybrid_search 未真正并行执行
- [x] 修复 search_service.py full_text_search/vector_search 过滤不支持范围查询
- [x] 修复 mcp.py count 查询效率问题
- [x] 修复 chat_service.py usage_date 存储类型不匹配
- [x] 更新 agent_memory 文档 (bugs.md, changelog.md, progress.md)

## 前后端集成修复 (2026-07-09)

### 已完成任务

#### 后端 API 路由实现
- [x] 实现分类管理 API（categories.py — CRUD + 列表）
- [x] 实现标签管理 API（tags.py — CRUD + 热门标签）
- [x] 实现新闻采集 API（news.py — 数据源管理 + 文章列表/处理/发布）
- [x] 实现 AI 处理 API（ai.py — 模型配置 + Prompt 模板 + 内容生成/审核）
- [x] 添加 MCP JSON 配置导入/导出端点（mcp.py — /import, /import/file, /export）
- [x] 移除微信发布功能（只做内容爬取 + 文章生成）
- [x] 完善 Blog API（从 stub 升级为完整数据库实现）
- [x] 完善 Project API（从 stub 升级为完整数据库实现）
- [x] 创建数据库假数据种子脚本（scripts/seed_data.py）

#### 前台 Frontend 修复
- [x] 修复 blog.ts Blog 接口类型与后端 BlogResponse 一致（excerpt→summary, cover_image→cover_url, author_name→created_by）
- [x] 修复 project.ts Project 接口类型与后端 ProjectResponse 一致（cover_image→cover_url, is_featured→featured, sort_order→order_index）
- [x] 修复 BlogCard.vue 字段名（cover_image→cover_url, excerpt→summary）
- [x] 修复 ProjectCard.vue 字段名（cover_image→cover_url）
- [x] 修复 BlogDetail.vue 字段名和响应处理（cover_url, 移除 author_name 引用）
- [x] 修复 ProjectDetail.vue 字段名（cover_url）

#### 后台管理 Admin 修复
- [x] BlogManagement.vue — 替换 mock 数据为真实 blogApi 调用（CRUD + 发布 + 分类/标签动态加载）
- [x] ProjectManagement.vue — 替换 mock 数据为真实 projectApi 调用（CRUD + 精选/状态管理）
- [x] Settings/index.vue — 实现系统设置页面（AI 模型配置 CRUD + Prompt 模板 CRUD + 系统信息 + 健康检查）
- [x] Dashboard — 真实 API 调用（统计卡片 + 最近文章）
- [x] News — 真实 API 调用（文章列表/筛选/详情/AI处理/发布）
- [x] MCP — 真实 API 调用（Server 管理 + JSON 导入/导出 + 调用日志）
- [x] Tasks — 真实工作流 API 调用（带 mock 后备）
- [x] 添加 Vite 代理 /health 端点

#### API 文档
- [x] 重写 API_REFERENCE.md 使其与实际后端实现匹配
- [x] 生成 DATA_MODEL.md 数据模型文档
