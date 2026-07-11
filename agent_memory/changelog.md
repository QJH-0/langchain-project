# 变更日志

## 前后端联调测试修复 (2026-07-11)

### 后端修复
- 修复 `src/wxai/api/v1/blogs.py` — `update_blog` 和 `create_blog` 在 `flush()` 后访问 `updated_at`/`created_at` 等 server-side default 列触发 `MissingGreenlet` 错误（列被标记为过期后异步访问触发同步 IO）
  - `update_blog`: 在 `_get_or_create_tags()` 调用前构建 `resp_data`，`updated_at` 使用 `datetime.utcnow()` 替代
  - `create_blog`: 使用 `blog_data` 中的值构建响应，`created_at`/`updated_at` 使用 `datetime.utcnow()` 替代
- 修复 `src/wxai/api/v1/projects.py` — `create_project` 和 `update_project` 的 `db.refresh()` 在异步模式下触发 `MissingGreenlet`
  - `create_project`: 改用 `flush()` + 直接构建 `ProjectResponse`，移除 `db.refresh()`
  - `update_project`: 在 `commit()` 前构建 `resp_data`，移除 `db.refresh()`
- 修复 `src/wxai/api/v1/blogs.py` — `list_blogs` 支持 `status=all` 返回所有状态博客（管理后台用）
- 修复 `src/wxai/api/v1/projects.py` — `list_projects` 新增 `status` 参数，支持 `status=all` 返回所有状态项目

### 前端修复
- 修复 `frontend/src/api/client.ts` — 响应拦截器适配后端直接返回数据格式（无 `code` 包装）
  - 成功响应直接返回 `res.data`，兼容带 `code` 字段的响应
  - HTTP 401/500 等错误从 `error.response.data.detail` 提取后端错误信息
  - 登录接口的 401 不触发重定向（密码错误场景）
- 修复 `admin/src/utils/request.ts` — 同上修复，适配后端直接返回数据格式
- 修复 `admin/src/views/content/BlogManagement.vue` — 博客列表请求使用 `status=all` 获取所有状态博客
- 修复 `admin/src/views/content/ProjectManagement.vue` — 项目列表请求使用 `status=all` 获取所有状态项目

### 测试验证
- 后端 API 全部验证通过：认证、博客 CRUD（含标签更新）、项目 CRUD、分类、标签、新闻、AI、工作流
- 前后端 Vite 代理联调验证通过：frontend (3001) + admin (3002) → backend (8000)
- PostgreSQL 数据库连接正常

## 前后端联调测试 (2026-07-09)

### 后端修复
- 修复 `src/wxai/core/dependencies.py` — 补全 `get_current_user_optional` 的 JWT 解析逻辑
- 修复 `src/wxai/models/news.py` — `metadata` 属性重命名为 `extra_metadata`（SQLAlchemy 保留字）
- 修复 `src/wxai/api/v1/auth.py` — 移除 passlib，直接使用 bcrypt 解决 bcrypt 5.0 兼容问题
- 修复 `src/wxai/db/session.py` — SQLite 禁用 `pool_pre_ping` 避免 MissingGreenlet
- 修复 `src/wxai/api/v1/blogs.py` — 使用 `BackgroundTasks` + 独立 session 异步增加浏览量，解决 commit 后属性过期 500 错误
- 修复 `src/wxai/api/v1/workflows.py` — `/{workflow_id}` 改为 `/{workflow_id:int}` 路径转换器，解决路由拦截 `/templates` 和 `/executions` 的问题

### 环境配置
- 修改 `.env` — `DATABASE_TYPE=sqlite` 用于本地快速测试

### 测试验证
- 初始化数据库并插入种子数据（8 篇博客、5 个项目、6 个分类、20 个标签、4 个新闻源、3 个 AI 模型、3 个 Prompt 模板）
- 前后端 Vite 代理联调验证通过（frontend:3000 + admin:3002 → backend:8000）
- 所有核心接口 CRUD 操作验证通过

## 前后端集成修复 (2026-07-09)

### 后端 API 路由实现
- 新增 `src/wxai/api/v1/categories.py` — 分类管理 API（CRUD + 列表）
- 新增 `src/wxai/api/v1/tags.py` — 标签管理 API（CRUD + 热门标签）
- 新增 `src/wxai/api/v1/news.py` — 新闻采集 API（数据源管理 + 文章列表/处理/发布）
- 新增 `src/wxai/api/v1/ai.py` — AI 处理 API（模型配置 + Prompt 模板 + 内容生成/审核）
- 更新 `src/wxai/api/v1/mcp.py` — 添加 JSON 配置导入/导出端点（/import, /import/file, /export）
- 更新 `src/wxai/api/v1/__init__.py` — 注册新模块路由，移除微信发布路由，MCP 路由可选注册
- 更新 `src/wxai/api/v1/blogs.py` — 从 stub 升级为完整数据库实现
- 更新 `src/wxai/api/v1/projects.py` — 从 stub 升级为完整数据库实现
- 新增 `scripts/seed_data.py` — 数据库假数据种子脚本

### 前台 Frontend 修复
- 修复 `frontend/src/api/blog.ts` — Blog 接口类型与后端 BlogResponse 对齐（excerpt→summary, cover_image→cover_url, author_name→created_by, id: string→number）
- 修复 `frontend/src/api/project.ts` — Project 接口类型与后端 ProjectResponse 对齐（cover_image→cover_url, is_featured→featured, sort_order→order_index, id: string→number）
- 修复 `frontend/src/components/blog/BlogCard.vue` — 字段名 cover_image→cover_url, excerpt→summary
- 修复 `frontend/src/components/project/ProjectCard.vue` — 字段名 cover_image→cover_url
- 修复 `frontend/src/views/blog/BlogDetail.vue` — 字段名 cover_url，移除不存在的 author_name 引用
- 修复 `frontend/src/views/project/ProjectDetail.vue` — 字段名 cover_url

### 后台管理 Admin 修复
- 重写 `admin/src/views/content/BlogManagement.vue` — 替换 mock 数据为真实 blogApi 调用（CRUD + 发布 + 分类/标签动态加载）
- 重写 `admin/src/views/content/ProjectManagement.vue` — 替换 mock 数据为真实 projectApi 调用（CRUD + 精选/状态管理）
- 重写 `admin/src/views/settings/index.vue` — 实现系统设置页面（AI 模型配置 CRUD + Prompt 模板 CRUD + 系统信息 + 健康检查）
- 更新 `admin/src/views/dashboard/index.vue` — 真实 API 调用（统计卡片 + 最近文章）
- 更新 `admin/src/views/news/index.vue` — 真实 API 调用（文章列表/筛选/详情/AI处理/发布）
- 更新 `admin/src/views/mcp/index.vue` — 真实 API 调用（Server 管理 + JSON 导入/导出 + 调用日志）
- 更新 `admin/src/views/tasks/index.vue` — 真实工作流 API 调用（带 mock 后备）
- 更新 `admin/src/api/index.ts` — 添加 categoryApi, tagApi, newsApi, aiApi, mcpApi，移除微信相关 API
- 更新 `admin/src/layout/index.vue` — 移除微信管理菜单项
- 更新 `admin/vite.config.ts` — 添加 /health 代理

### API 文档
- 重写 `docs/API_REFERENCE.md` — 与实际后端实现匹配，遵循 API 文档最佳实践
- 新增 `docs/DATA_MODEL.md` — 完整数据模型文档

### 需求变更
- 微信公众号发布功能暂时不实现，只做内容爬取 + 文章生成
- MCP 功能按照导入 JSON 配置文件导入 MCP Server 的方式实现（兼容 Claude Desktop / Cursor 格式）

## 数据模型与 API 文档完善 (2026-07-09)

### 新增文档
- `docs/DATA_MODEL.md` — 完整数据模型文档，覆盖全部 25 个数据实体
- `docs/API_REFERENCE.md` — 完整 API 参考文档，覆盖 16 个模块的全部接口

### 新增数据模型
- `src/wxai/models/content.py` — 内容管理模型（Blog, Category, Tag, blog_tags, Project, Page, File）
- `src/wxai/models/news.py` — 新闻采集模型（NewsSource, NewsArticle）
- `src/wxai/models/ai.py` — AI 处理模型（PromptTemplate, AIModelConfig）

### 新增 Schemas
- `src/wxai/schemas/content.py` — 内容管理 Schema（分类/标签/博客/项目/页面/文件）
- `src/wxai/schemas/news.py` — 新闻采集 Schema
- `src/wxai/schemas/ai.py` — AI 处理 Schema（Prompt 模板/模型配置/内容生成/审核）

### 修改文件
- `src/wxai/models/user.py` — 添加 avatar_url, bio, daily_ai_quota 字段和 blogs 关系
- `src/wxai/models/__init__.py` — 导入所有新模型
- `src/wxai/schemas/__init__.py` — 导入所有新 Schema
- `src/wxai/api/v1/blogs.py` — 从 stub 升级为完整数据库实现（CRUD + 列表 + 热门/最新 + 详情 + 相关推荐）
- `src/wxai/api/v1/projects.py` — 从 stub 升级为完整数据库实现（CRUD + 列表 + 精选 + 详情）

### 新增迁移
- `alembic/versions/20260709_1000_012_add_content_news_ai_models.py` — 创建 12 个新表，为 users 表添加 3 个字段

### 技术实现
- Blog 模型支持分类（外键）、标签（多对多）、软删除、SEO 字段、阅读时间自动计算
- Project 模型支持技术栈（JSON 数组）、精选/置顶、排序权重、时间线
- NewsArticle 模型支持 AI 处理结果、微信发布状态、工作流状态持久化
- 公开接口与管理接口分离，公开接口仅返回已发布且可见的内容
- 前端兼容的 API 响应格式（BlogListResponse、ProjectListResponse）

## 模块级代码审查修复 (2026-07-08)

### 修复的运行时 Bug
- 修复 `schemas/search.py` 中 `IndexCreateRequest.content_ids` 使用 Pydantic v1 废弃的 `min_items`/`max_items`，改为 v2 的 `min_length`/`max_length`
- 修复 `core/app.py` 中 `/metrics` 端点每次创建空 `CollectorRegistry`，改为使用全局 `REGISTRY` 并返回带正确 `Content-Type` 的 `Response`
- 修复 `main.py` 中 `uvicorn.run()` 硬编码 host/port，改为使用 `settings.HOST`/`settings.PORT`/`settings.DEBUG`
- 修复 `api/v1/workflows.py` 中 `trigger_workflow` 使用不存在的 `request.trigger_type` 字段，改为硬编码 `"manual"`
- 修复 `api/v1/workflows.py` 中 `_execute_workflow_async` 接收已关闭的请求级 db session，改为内部创建独立 `async_session()`
- 修复 `services/rag_chat_service.py` 中 `hybrid_search()` 调用参数错误（`content_types`/`limit` 不存在），改为正确的 `index_names`/`k` 并解包返回元组
- 修复 `api/v1/search.py` 中 SSE 错误消息通过 f-string 拼接 JSON 导致格式破坏，改为使用 `json.dumps()`
- 修复 `services/search_service.py` 中 `hybrid_search` 的 BM25 和向量搜索未并行执行，改为 `asyncio.gather()`
- 修复 `services/search_service.py` 中 `full_text_search`/`vector_search` 过滤条件不支持范围查询（日期范围），增加 `range` 查询支持
- 修复 `api/v1/mcp.py` 中 `list_call_logs` count 查询加载所有 ID 到内存，改为 `select(func.count())` + `scalar()`
- 修复 `services/chat_service.py` 中 `QuotaUsage.usage_date` 存储 `date` 对象到 `DateTime` 列，改为存储 UTC 0 点的 `datetime`

### 修改文件
- `src/wxai/schemas/search.py` - 修复 Pydantic v2 语法兼容
- `src/wxai/core/app.py` - 修复 /metrics 端点
- `src/wxai/main.py` - 使用 settings 配置
- `src/wxai/api/v1/workflows.py` - 修复 trigger_type 和后台任务 db session
- `src/wxai/services/rag_chat_service.py` - 修复 hybrid_search 调用参数
- `src/wxai/api/v1/search.py` - 修复 SSE JSON 转义
- `src/wxai/services/search_service.py` - 修复并行执行和范围查询
- `src/wxai/api/v1/mcp.py` - 修复 count 查询效率
- `src/wxai/services/chat_service.py` - 修复 usage_date 类型

## 项目启动审查修复 (2026-07-08)

### 修复的启动阻断问题
- 修复 `app.py` 顶层导入未安装的 `opentelemetry-exporter-jaeger` 包，改为 try/except 可选导入
- 重写 `schemas/__init__.py`，仅导入实际存在的模块（workflow, search, mcp）
- 重写 `api/v1/__init__.py`，仅导入实际存在的模块，MCP 路由可选注册
- 移除 `workflow_engine.py` 中不存在的 `async_engine` 导入
- 修正 `workflow_engine.py` 中 `CompiledStateGraph` 的导入路径为 `langgraph.graph.state`
- 将 `workflow_engine.py` 中 `SqliteSaver` 改为可选导入，降级到 `MemorySaver`
- 修复 `workflow_engine.py` 中 PostgresSaver URL 格式（去除 `+asyncpg` 后缀）
- 使工作流引擎初始化失败时降级运行，不阻断应用启动
- 创建缺失的 `core/deps.py`（get_db 依赖）
- 创建缺失的 `core/dependencies.py`（get_current_user_optional 依赖）
- 创建缺失的 `api/v1/auth.py`（get_current_user 依赖和路由）
- 创建缺失的 `models/user.py`（User 模型）
- 创建缺失的 `core/celery_app.py`（Celery 应用配置）
- 补全缺失的 `__init__.py` 文件（wxai, core, services, api）
- 修复 `search.py` API 中缺少的 `IndexStatusResponse` 导入
- 修复 `workflows.py` API 中 `_add_execution_status` 函数缺少 `async` 关键字
- 修复 `Dockerfile` 中 pip install 在源码和 README 复制之前执行的问题
- 修复 `pyproject.toml` 缺少 `opentelemetry-exporter-jaeger`、`psycopg`、`aiosqlite` 依赖
- 修复 `alembic/env.py` 使用异步 URL 执行同步迁移的问题
- 修复 `db/session.py` 未根据 DATABASE_TYPE 动态构建 URL
- 移除 `docker-compose.yml` 废弃的 `version: '3.8'` 字段
- 添加 `DATABASE_TYPE` 环境变量到 docker-compose API 服务
- 创建 `nginx/ssl` 目录，避免 Docker 挂载失败
- 改进 `start.bat` 和 `init_db.bat` 启动脚本

### 新增文件
- `src/wxai/__init__.py` - 包初始化
- `src/wxai/core/__init__.py` - 核心模块初始化
- `src/wxai/services/__init__.py` - 服务模块初始化
- `src/wxai/api/__init__.py` - API 模块初始化
- `src/wxai/core/deps.py` - 数据库会话依赖
- `src/wxai/core/dependencies.py` - 通用依赖（用户认证等）
- `src/wxai/core/celery_app.py` - Celery 应用配置
- `src/wxai/api/v1/auth.py` - 认证 API 路由（最小实现）
- `src/wxai/models/user.py` - 用户模型（最小实现）

### 验证结果
- Python 应用创建成功，所有核心路由正确注册
- 服务器启动成功，`/health` 端点返回 `{"status":"ok","workflow_engine":"initialized"}`
- Docker Compose 配置语法验证通过
- 所有 Docker 挂载文件和目录验证存在

## Phase 13: 端到端集成与部署 (2026-07-08)

### 新增功能
- 完整的 Docker Compose 编排配置（13 个服务）
- Prometheus 监控系统配置
- Grafana 可视化仪表板
- Jaeger 分布式追踪集成
- Sentry 错误追踪集成
- PostgreSQL 自动备份脚本
- Elasticsearch 快照脚本
- Nginx 反向代理配置
- OpenTelemetry 全链路追踪
- 生产级部署手册
- 运维手册

### 代码审查修复 (2026-07-08)
- 修复工作流引擎缺少 DatabaseType 导入
- 修复工作流模型导入路径错误
- 添加 DEFAULT_MODEL 配置项
- 移除不安全的默认 SECRET_KEY，强制要求环境变量
- 实现统一的 API 响应格式包装（core/response.py）
- 实现基于 Redis 的请求限流中间件（core/rate_limit.py）
- 完善 Redis 连接池管理，添加优雅关闭机制
- 优化 ES 重试机制，添加熔断器模式（core/circuit_breaker.py）
- 实现数据库查询缓存工具（core/cache.py）
- 实现 CSRF 保护中间件（core/csrf.py）
- 增强日志记录，添加 trace_id 传播（core/logging.py）
- 添加详细的性能监控指标（core/metrics.py）

### 新增文件
- `docker-compose.yml` - 完整的 Docker Compose 编排配置
- `Dockerfile` - 后端应用 Docker 镜像
- `frontend/Dockerfile` - 前台前端 Docker 镜像
- `admin/Dockerfile` - 后台管理 Docker 镜像
- `nginx/nginx.conf` - Nginx 反向代理配置
- `monitoring/prometheus/prometheus.yml` - Prometheus 配置
- `monitoring/prometheus/rules/alerts.yml` - Prometheus 告警规则（15 条规则）
- `monitoring/grafana/datasources/prometheus.yml` - Grafana 数据源配置
- `monitoring/grafana/dashboards/dashboard.yml` - Grafana 仪表板配置
- `monitoring/grafana/dashboards/wxai-overview.json` - 系统概览仪表板
- `scripts/postgres-backup.sh` - PostgreSQL 备份脚本
- `scripts/es-snapshot.sh` - Elasticsearch 快照脚本
- `docs/DEPLOYMENT.md` - 部署手册
- `docs/OPERATIONS.md` - 运维手册

### 修改文件
- `src/wxai/core/app.py` - 集成 OpenTelemetry 和 Sentry
- `src/wxai/core/config.py` - 添加 Jaeger 和 Sentry 配置
- `agent_memory/context.md` - 更新当前阶段为 Phase 13
- `agent_memory/progress.md` - 记录 Phase 13 进度

### 技术实现
- Docker Compose 多服务编排
- Prometheus + Grafana 监控体系
- OpenTelemetry + Jaeger 分布式追踪
- Sentry 错误追踪和性能监控
- 自动化备份策略
- Nginx 反向代理和负载均衡
- 生产级配置管理

### 待完善
- 全链路测试需要真实环境验证（测试脚本已创建）
- 性能压测需要 k6 工具执行（测试脚本已创建）
- 安全扫描需要 OWASP ZAP 执行（配置文件已创建）

## Phase 12: 后台管理前端 (2026-07-08)

### 新增功能
- 后台管理项目完整实现（Vue 3 + Vite + TypeScript + Pinia + Vue Router 4 + Element Plus）
- 登录页面（JWT 登录、记住我）
- 路由守卫和权限控制
- 布局组件（侧边栏、顶部导航、面包屑）
- 仪表盘页面（统计卡片、ECharts 趋势图、系统健康状态）
- 内容管理模块（博客/项目/页面 CRUD）
- 文章管理（采集文章列表、AI 处理进度、手动发布）
- 其他管理模块占位页面（任务管理、微信管理、MCP 管理、系统设置）

### 新增文件
- `admin/package.json` - 后台管理项目依赖配置
- `admin/tsconfig.json` - TypeScript 配置
- `admin/vite.config.ts` - Vite 构建配置
- `admin/.eslintrc.cjs` - ESLint 配置
- `admin/.prettierrc` - Prettier 配置
- `admin/.gitignore` - Git 忽略文件
- `admin/index.html` - 入口 HTML
- `admin/.env.example` - 环境变量示例
- `admin/src/main.ts` - 应用入口
- `admin/src/App.vue` - 根组件
- `admin/src/router/index.ts` - 路由配置
- `admin/src/permission.ts` - 路由守卫
- `admin/src/stores/user.ts` - 用户状态管理
- `admin/src/utils/auth.ts` - Token 管理
- `admin/src/utils/cache.ts` - 缓存管理
- `admin/src/utils/errorCode.ts` - 错误码映射
- `admin/src/utils/message.ts` - 消息提示
- `admin/src/utils/request.ts` - Axios 客户端
- `admin/src/utils/ruoyi.ts` - 参数序列化
- `admin/src/layout/index.vue` - 布局组件
- `admin/src/layout/Breadcrumb.vue` - 面包屑导航
- `admin/src/views/login/index.vue` - 登录页面
- `admin/src/views/dashboard/index.vue` - 仪表盘
- `admin/src/views/content/index.vue` - 内容管理
- `admin/src/views/content/BlogManagement.vue` - 博客管理
- `admin/src/views/content/ProjectManagement.vue` - 项目管理
- `admin/src/views/content/PageManagement.vue` - 页面管理
- `admin/src/views/news/index.vue` - 文章管理
- `admin/src/views/tasks/index.vue` - 任务管理
- `admin/src/views/wechat/index.vue` - 微信管理
- `admin/src/views/mcp/index.vue` - MCP 管理
- `admin/src/views/settings/index.vue` - 系统设置
- `admin/src/views/error/404.vue` - 404 错误页面
- `admin/src/vite-env.d.ts` - Vite 类型声明

### 技术实现
- Vue 3 组合式 API
- TypeScript 类型安全
- Pinia 状态管理
- Vue Router 4 路由
- Element Plus UI 框架
- ECharts 图表库
- Axios HTTP 客户端
- 路由守卫和权限控制
- 响应式布局

### 待完善
- Markdown 编辑器集成
- 文件选择器
- 任务管理详细实现
- 微信管理详细实现
- MCP 管理详细实现
- 系统设置详细实现

## Phase 11: 前端开发 (2026-07-07)

### 代码审查优化 (2026-07-08)
参考 ruo-yi-vue3-fastapi 项目进行代码审查和优化：

- 增强 API 客户端
  - 添加错误码映射（errorCode.ts）
  - 添加防重复提交机制（sessionCache）
  - 添加统一错误提示（message.ts）
  - 处理业务状态码和二进制数据
  - GET 请求参数序列化

- 添加用户认证 Store
  - 集中管理 token 和用户信息
  - 提供 login/logout/getInfo/refreshToken actions
  - 权限和角色管理

- 增强路由配置
  - 添加路由元信息（title、icon、hidden、permissions）
  - 添加 404/401 错误页面
  - TypeScript 类型扩展

- 添加工具函数
  - auth.ts: Token 管理
  - cache.ts: 缓存管理（localStorage/sessionStorage）
  - ruoyi.ts: 参数序列化、blob 验证
  - message.ts: 统一消息提示

### 新增功能
- 前端项目完整实现（Vue 3 + Vite + TypeScript + Pinia + Vue Router 4）
- Tailwind CSS 响应式布局和深色模式支持
- 首页（个人简介、最新文章、精选项目）
- 博客模块（列表分页筛选、详情页 Markdown 渲染）
- 项目模块（列表技术栈筛选、详情页 GitHub 链接）
- 搜索页面（搜索输入、结果高亮、分类筛选）
- 关于页面（技能标签、经历时间线）
- API 客户端（Blog、Project、Search）

### 新增文件
- `frontend/package.json` - 前端项目依赖配置
- `frontend/tsconfig.json` - TypeScript 配置
- `frontend/vite.config.ts` - Vite 构建配置
- `frontend/tailwind.config.js` - Tailwind CSS 配置
- `frontend/postcss.config.js` - PostCSS 配置
- `frontend/.eslintrc.cjs` - ESLint 配置
- `frontend/.prettierrc` - Prettier 配置
- `frontend/.gitignore` - Git 忽略文件
- `frontend/index.html` - 入口 HTML
- `frontend/.env.example` - 环境变量示例
- `frontend/src/main.ts` - 应用入口
- `frontend/src/App.vue` - 根组件
- `frontend/src/style.css` - 全局样式
- `frontend/src/router/index.ts` - 路由配置
- `frontend/src/stores/theme.ts` - 主题状态管理
- `frontend/src/api/client.ts` - Axios 客户端
- `frontend/src/api/blog.ts` - 博客 API
- `frontend/src/api/project.ts` - 项目 API
- `frontend/src/api/search.ts` - 搜索 API
- `frontend/src/components/layout/Navbar.vue` - 导航栏
- `frontend/src/components/layout/Footer.vue` - 页脚
- `frontend/src/components/blog/BlogCard.vue` - 博客卡片
- `frontend/src/components/project/ProjectCard.vue` - 项目卡片
- `frontend/src/views/Home.vue` - 首页
- `frontend/src/views/blog/BlogList.vue` - 博客列表
- `frontend/src/views/blog/BlogDetail.vue` - 博客详情
- `frontend/src/views/project/ProjectList.vue` - 项目列表
- `frontend/src/views/project/ProjectDetail.vue` - 项目详情
- `frontend/src/views/Search.vue` - 搜索页面
- `frontend/src/views/About.vue` - 关于页面
- `frontend/src/vite-env.d.ts` - Vite 类型声明

### 技术实现
- Vue 3 组合式 API
- TypeScript 类型安全
- Pinia 状态管理
- Vue Router 4 路由
- Tailwind CSS 样式
- Axios HTTP 客户端
- marked Markdown 渲染
- DOMPurify XSS 防护
- highlight.js 代码高亮
- dayjs 日期处理
- 深色模式切换（localStorage 持久化）
- 响应式布局（移动端适配）

### 修复问题
- 移除 @vueuse/core 依赖，使用原生 debounce 实现
- 修复 TypeScript 编译错误（API 响应类型转换）
- 修复未使用的参数警告
- 修复 CSS @import 顺序警告

### 待完善
- SEO 优化（SSR/预渲染、OG Tags、结构化数据）
- 博客详情页代码高亮集成
- Mermaid 图表渲染
- 分类、标签、技术栈的动态加载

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
