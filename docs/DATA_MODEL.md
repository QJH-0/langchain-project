# WXAI 智能内容平台 — 数据模型文档

**版本**: v1.0
**日期**: 2026-07-09
**技术栈**: SQLAlchemy 2.0 (Mapped 语法) + PostgreSQL 16 (JSONB / ARRAY) / SQLite (降级)

---

## 目录

1. [模型总览](#1-模型总览)
2. [用户与认证模块](#2-用户与认证模块)
3. [内容管理模块](#3-内容管理模块)
4. [新闻采集模块](#4-新闻采集模块)
5. [AI 处理模块](#5-ai-处理模块)
6. [工作流编排模块](#6-工作流编排模块)
7. [搜索与对话模块](#7-搜索与对话模块)
8. [微信发布模块](#8-微信发布模块)
9. [MCP 集成模块](#9-mcp-集成模块)
10. [额度管理模块](#10-额度管理模块)
11. [ER 关系图](#11-er-关系图)

---

## 1. 模型总览

| 模块 | 模型 | 表名 | 状态 |
|------|------|------|------|
| 用户认证 | User | `users` | ✅ 已实现 |
| 内容管理 | Blog | `blogs` | ✅ 已实现 |
| 内容管理 | Category | `categories` | ✅ 已实现 |
| 内容管理 | Tag | `tags` | ✅ 已实现 |
| 内容管理 | BlogTag | `blog_tags` | ✅ 已实现 |
| 内容管理 | Project | `projects` | ✅ 已实现 |
| 内容管理 | Page | `pages` | ✅ 已实现 |
| 内容管理 | File | `files` | ✅ 已实现 |
| 新闻采集 | NewsSource | `news_sources` | ✅ 已实现 |
| 新闻采集 | NewsArticle | `news_articles` | ✅ 已实现 |
| AI 处理 | PromptTemplate | `prompt_templates` | ✅ 已实现 |
| AI 处理 | AIModelConfig | `ai_model_configs` | ✅ 已实现 |
| 工作流 | Workflow | `workflows` | ✅ 已实现 |
| 工作流 | WorkflowExecution | `workflow_executions` | ✅ 已实现 |
| 工作流 | WorkflowNodeExecution | `workflow_node_executions` | ✅ 已实现 |
| 搜索对话 | SearchSession | `search_sessions` | ✅ 已实现 |
| 搜索对话 | ChatMessage | `chat_messages` | ✅ 已实现 |
| 搜索对话 | SearchIndex | `search_indices` | ✅ 已实现 |
| 搜索对话 | SearchSuggestion | `search_suggestions` | ✅ 已实现 |
| 微信发布 | WeChatAccount | `wechat_accounts` | ⏳ 计划中 |
| 微信发布 | WeChatDraft | `wechat_drafts` | ⏳ 计划中 |
| MCP 集成 | MCPServerConfig | `mcp_server_configs` | ✅ 已实现 |
| MCP 集成 | MCPToolRegistration | `mcp_tool_registrations` | ✅ 已实现 |
| MCP 集成 | MCPToolCallLog | `mcp_tool_call_logs` | ✅ 已实现 |
| 额度管理 | QuotaUsage | `quota_usages` | ✅ 已实现 |

---

## 2. 用户与认证模块

### User（用户）

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | Integer | PK, AUTO | 主键 |
| username | String(100) | UNIQUE, NOT NULL | 用户名 |
| email | String(200) | UNIQUE | 邮箱 |
| hashed_password | String(200) | | 密码哈希 (bcrypt) |
| full_name | String(200) | | 全名 |
| avatar_url | String(500) | | 头像 URL |
| bio | Text | | 个人简介 |
| role | String(50) | DEFAULT 'user' | 角色: admin / editor / user |
| is_active | Boolean | DEFAULT TRUE | 是否启用 |
| is_superuser | Boolean | DEFAULT FALSE | 是否超级管理员 |
| daily_ai_quota | Integer | DEFAULT 50 | 每日 AI 调用额度 |
| last_login_at | DateTime | | 最后登录时间 |
| created_at | DateTime | DEFAULT now() | 创建时间 |
| updated_at | DateTime | DEFAULT now(), ON UPDATE | 更新时间 |

**关系**:
- `blogs` → Blog (one-to-many, back_populates="author")
- `projects` → Project (one-to-many)
- `conversations` → SearchSession (one-to-many)

---

## 3. 内容管理模块

### Blog（博客文章）

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | Integer | PK, AUTO | 主键 |
| title | String(200) | NOT NULL, INDEX | 标题 |
| slug | String(200) | UNIQUE, INDEX | URL 友好标识 |
| summary | String(500) | | 摘要 |
| content | Text | NOT NULL | 正文 (Markdown) |
| category_id | Integer | FK → categories.id, INDEX | 分类 ID |
| status | String(20) | DEFAULT 'draft', INDEX | 状态: draft / published / archived |
| visible | Boolean | DEFAULT TRUE | 是否可见 |
| cover_url | String(500) | | 封面图 URL |
| reading_time | Integer | DEFAULT 0 | 阅读时间（分钟） |
| view_count | Integer | DEFAULT 0 | 浏览量 |
| seo_title | String(200) | | SEO 标题 |
| seo_description | String(500) | | SEO 描述 |
| seo_keywords | String(500) | | SEO 关键词 |
| is_deleted | Boolean | DEFAULT FALSE | 软删除标记 |
| published_at | DateTime | INDEX | 发布时间 |
| created_by | Integer | FK → users.id, INDEX | 创建者 ID |
| created_at | DateTime | DEFAULT now() | 创建时间 |
| updated_at | DateTime | DEFAULT now(), ON UPDATE | 更新时间 |

**关系**:
- `author` → User (back_populates="blogs")
- `category` → Category (back_populates="blogs")
- `tags` → Tag (many-to-many via BlogTag)

### Category（分类）

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | Integer | PK, AUTO | 主键 |
| name | String(100) | UNIQUE, NOT NULL | 分类名称 |
| slug | String(100) | UNIQUE, INDEX | URL 标识 |
| description | String(500) | | 描述 |
| sort_order | Integer | DEFAULT 0 | 排序权重 |
| is_active | Boolean | DEFAULT TRUE | 是否启用 |
| created_at | DateTime | DEFAULT now() | 创建时间 |
| updated_at | DateTime | DEFAULT now(), ON UPDATE | 更新时间 |

**关系**:
- `blogs` → Blog (back_populates="category")

### Tag（标签）

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | Integer | PK, AUTO | 主键 |
| name | String(100) | UNIQUE, NOT NULL | 标签名称 |
| slug | String(100) | UNIQUE, INDEX | URL 标识 |
| created_at | DateTime | DEFAULT now() | 创建时间 |

**关系**:
- `blogs` → Blog (many-to-many via BlogTag)

### BlogTag（博客-标签关联）

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| blog_id | Integer | FK → blogs.id, PK | 博客 ID |
| tag_id | Integer | FK → tags.id, PK | 标签 ID |

### Project（项目）

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | Integer | PK, AUTO | 主键 |
| title | String(200) | NOT NULL, INDEX | 项目名称 |
| slug | String(200) | UNIQUE, INDEX | URL 标识 |
| description | Text | NOT NULL | 项目描述 |
| content | Text | | 项目详情 (Markdown) |
| tech_stack | JSON | DEFAULT [] | 技术栈标签列表 |
| github_url | String(500) | | GitHub 链接 |
| demo_url | String(500) | | Demo 链接 |
| cover_url | String(500) | | 封面图 URL |
| status | String(20) | DEFAULT 'draft' | 状态: draft / published / archived |
| visible | Boolean | DEFAULT TRUE | 是否可见 |
| featured | Boolean | DEFAULT FALSE, INDEX | 是否精选 |
| order_index | Integer | DEFAULT 0 | 排序权重 |
| stars | Integer | DEFAULT 0 | GitHub 星标数 |
| start_date | Date | | 开始时间 |
| end_date | Date | | 完成时间 |
| is_deleted | Boolean | DEFAULT FALSE | 软删除 |
| published_at | DateTime | INDEX | 发布时间 |
| created_by | Integer | FK → users.id | 创建者 ID |
| created_at | DateTime | DEFAULT now() | 创建时间 |
| updated_at | DateTime | DEFAULT now(), ON UPDATE | 更新时间 |

### Page（静态页面）

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | Integer | PK, AUTO | 主键 |
| title | String(200) | NOT NULL | 页面标题 |
| slug | String(100) | UNIQUE, INDEX | 页面标识 (home/about/contact...) |
| content | JSON | NOT NULL | 页面内容 (JSONB) |
| seo_title | String(200) | | SEO 标题 |
| seo_description | String(500) | | SEO 描述 |
| is_published | Boolean | DEFAULT FALSE | 是否发布 |
| created_at | DateTime | DEFAULT now() | 创建时间 |
| updated_at | DateTime | DEFAULT now(), ON UPDATE | 更新时间 |

### File（文件）

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | Integer | PK, AUTO | 主键 |
| filename | String(255) | NOT NULL | 存储文件名 |
| original_filename | String(255) | NOT NULL | 原始文件名 |
| mime_type | String(100) | NOT NULL | MIME 类型 |
| file_size | Integer | NOT NULL | 文件大小 (bytes) |
| content_hash | String(64) | INDEX | SHA-256 哈希 (去重) |
| storage_key | String(500) | UNIQUE | MinIO/S3 存储键 |
| storage_url | String(1000) | NOT NULL | 访问 URL |
| thumbnail_urls | JSON | | 缩略图 {small, medium, large} |
| uploaded_by | Integer | FK → users.id, INDEX | 上传者 ID |
| created_at | DateTime | DEFAULT now() | 创建时间 |

---

## 4. 新闻采集模块

### NewsSource（新闻数据源）

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | Integer | PK, AUTO | 主键 |
| name | String(100) | NOT NULL, UNIQUE | 数据源名称 |
| source_type | String(20) | NOT NULL | 类型: rss / api / web |
| url | String(2000) | NOT NULL | 数据源 URL |
| config | JSON | | 采集配置 (选择器、请求头等) |
| keywords | JSON | DEFAULT [] | 监控关键词 |
| crawl_frequency | String(50) | DEFAULT 'hourly' | 采集频率 |
| is_active | Boolean | DEFAULT TRUE, INDEX | 是否启用 |
| last_crawled_at | DateTime | | 最后采集时间 |
| last_status | String(20) | | 最后状态: success / failed |
| last_error | Text | | 最后错误信息 |
| success_count | Integer | DEFAULT 0 | 成功采集次数 |
| failure_count | Integer | DEFAULT 0 | 失败采集次数 |
| created_at | DateTime | DEFAULT now() | 创建时间 |
| updated_at | DateTime | DEFAULT now(), ON UPDATE | 更新时间 |

**关系**:
- `articles` → NewsArticle (one-to-many)

### NewsArticle（新闻文章）

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | Integer | PK, AUTO | 主键 |
| source_id | Integer | FK → news_sources.id, INDEX | 数据源 ID |
| title | String(500) | NOT NULL, INDEX | 标题 |
| original_content | Text | NOT NULL | 原始内容 (Markdown) |
| processed_content | Text | | AI 处理后内容 |
| html_content | Text | | HTML 内容 |
| source_url | String(2000) | NOT NULL, INDEX | 来源 URL |
| source_name | String(100) | INDEX | 来源名称 |
| author | String(200) | | 作者 |
| published_at | DateTime | INDEX | 原文发布时间 |
| status | String(20) | DEFAULT 'pending', INDEX | 状态: pending / processing / processed / published / failed |
| keywords | JSON | DEFAULT [] | 关键词列表 |
| ai_summary | Text | | AI 摘要 |
| ai_titles | JSON | DEFAULT [] | AI 生成标题候选 |
| ai_content | JSON | | 结构化 AI 输出 |
| ai_tags | JSON | DEFAULT [] | AI 标签 |
| sentiment | String(20) | | 情感: positive / neutral / negative |
| wechat_draft_id | String(100) | | 微信草稿 ID |
| wechat_media_id | String(100) | | 微信素材 ID |
| retry_count | Integer | DEFAULT 0 | 重试次数 |
| workflow_state | JSON | DEFAULT {} | LangGraph 工作流状态 |
| metadata | JSON | DEFAULT {} | 元数据 |
| created_at | DateTime | DEFAULT now() | 创建时间 |
| updated_at | DateTime | DEFAULT now(), ON UPDATE | 更新时间 |

**关系**:
- `source` → NewsSource (back_populates="articles")

---

## 5. AI 处理模块

### PromptTemplate（Prompt 模板）

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | Integer | PK, AUTO | 主键 |
| name | String(100) | NOT NULL, UNIQUE, INDEX | 模板名称 |
| description | String(500) | | 模板描述 |
| system_prompt | Text | | 系统提示 |
| user_prompt | Text | NOT NULL | 用户提示模板 (Jinja2) |
| few_shot_examples | JSON | | 少样本示例 |
| variables_schema | JSON | | 变量 JSON Schema |
| version | Integer | DEFAULT 1 | 版本号 |
| is_active | Boolean | DEFAULT TRUE | 是否激活 |
| category | String(50) | DEFAULT 'general' | 分类 |
| created_by | Integer | FK → users.id | 创建者 |
| created_at | DateTime | DEFAULT now() | 创建时间 |
| updated_at | DateTime | DEFAULT now(), ON UPDATE | 更新时间 |

### AIModelConfig（AI 模型配置）

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | Integer | PK, AUTO | 主键 |
| name | String(100) | NOT NULL, UNIQUE | 模型配置名称 |
| provider | String(50) | NOT NULL | 提供商: openai / anthropic / ollama |
| model_name | String(100) | NOT NULL | 模型名称 |
| api_key | String(500) | | API Key (加密存储) |
| base_url | String(500) | | API Base URL |
| is_default | Boolean | DEFAULT FALSE | 是否默认模型 |
| is_active | Boolean | DEFAULT TRUE | 是否启用 |
| max_tokens | Integer | DEFAULT 4096 | 最大 Token |
| temperature | Float | DEFAULT 0.7 | 温度参数 |
| priority | Integer | DEFAULT 0 | 路由优先级 |
| config | JSON | | 额外配置 |
| created_at | DateTime | DEFAULT now() | 创建时间 |
| updated_at | DateTime | DEFAULT now(), ON UPDATE | 更新时间 |

---

## 6. 工作流编排模块

### Workflow（工作流定义）

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | Integer | PK, AUTO | 主键 |
| name | String(200) | NOT NULL | 工作流名称 |
| description | Text | | 描述 |
| workflow_type | String(50) | NOT NULL, INDEX | 类型: news_processing / blog_publishing / custom |
| definition | JSON | NOT NULL | 工作流定义 (节点和边) |
| config | JSON | | 工作流配置 |
| is_active | Boolean | DEFAULT TRUE, INDEX | 是否启用 |
| is_template | Boolean | DEFAULT FALSE, INDEX | 是否模板 |
| total_executions | Integer | DEFAULT 0 | 总执行次数 |
| success_executions | Integer | DEFAULT 0 | 成功次数 |
| failure_executions | Integer | DEFAULT 0 | 失败次数 |
| created_at | DateTime | DEFAULT now() | 创建时间 |
| updated_at | DateTime | DEFAULT now(), ON UPDATE | 更新时间 |

**关系**:
- `executions` → WorkflowExecution (one-to-many, cascade delete)

### WorkflowExecution（工作流执行记录）

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | Integer | PK, AUTO | 主键 |
| workflow_id | Integer | FK → workflows.id, CASCADE | 工作流 ID |
| thread_id | String(100) | NOT NULL, UNIQUE | LangGraph 线程 ID |
| run_id | String(100) | | 运行 ID |
| trigger_type | String(50) | DEFAULT 'manual' | 触发: manual / scheduled / webhook |
| trigger_user_id | String(36) | | 触发用户 ID |
| trigger_data | JSON | | 触发数据 |
| status | String(20) | DEFAULT 'pending', INDEX | pending / running / completed / failed / cancelled |
| input_data | JSON | | 输入数据 |
| output_data | JSON | | 输出数据 |
| error_message | Text | | 错误信息 |
| error_stack | Text | | 错误堆栈 |
| started_at | DateTime | | 开始时间 |
| completed_at | DateTime | | 完成时间 |
| duration_seconds | Float | | 执行时长 |
| created_at | DateTime | DEFAULT now() | 创建时间 |
| updated_at | DateTime | DEFAULT now(), ON UPDATE | 更新时间 |

**关系**:
- `workflow` → Workflow (back_populates="executions")
- `nodes` → WorkflowNodeExecution (one-to-many, cascade delete)

### WorkflowNodeExecution（工作流节点执行记录）

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | Integer | PK, AUTO | 主键 |
| execution_id | Integer | FK → workflow_executions.id, CASCADE | 执行 ID |
| node_name | String(200) | NOT NULL, INDEX | 节点名称 |
| node_type | String(50) | NOT NULL | 节点类型 |
| status | String(20) | DEFAULT 'pending', INDEX | pending / running / completed / failed / skipped |
| retry_count | Integer | DEFAULT 0 | 重试次数 |
| max_retries | Integer | DEFAULT 3 | 最大重试 |
| input_data | JSON | | 节点输入 |
| output_data | JSON | | 节点输出 |
| error_message | Text | | 错误信息 |
| started_at | DateTime | | 开始时间 |
| completed_at | DateTime | | 完成时间 |
| duration_seconds | Float | | 执行时长 |
| created_at | DateTime | DEFAULT now() | 创建时间 |
| updated_at | DateTime | DEFAULT now(), ON UPDATE | 更新时间 |

---

## 7. 搜索与对话模块

### SearchSession（搜索/对话会话）

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | Integer | PK, AUTO | 主键 |
| user_id | String(36) | INDEX | 用户 ID |
| session_id | String(100) | NOT NULL, UNIQUE | 会话 ID |
| title | String(200) | | 会话标题 |
| total_messages | Integer | DEFAULT 0 | 总消息数 |
| total_tokens | Integer | DEFAULT 0 | 总 Token 数 |
| is_active | Boolean | DEFAULT TRUE | 是否活跃 |
| is_deleted | Boolean | DEFAULT FALSE | 软删除 |
| created_at | DateTime | DEFAULT now() | 创建时间 |
| updated_at | DateTime | DEFAULT now(), ON UPDATE | 更新时间 |
| last_message_at | DateTime | | 最后消息时间 |

**关系**:
- `messages` → ChatMessage (one-to-many, cascade delete)

### ChatMessage（聊天消息）

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | Integer | PK, AUTO | 主键 |
| session_id | Integer | FK → search_sessions.id, CASCADE | 会话 ID |
| role | String(20) | NOT NULL | 角色: user / assistant / system |
| content | Text | NOT NULL | 消息内容 |
| search_results | JSON | | RAG 检索结果 |
| sources | JSON | | 引用来源 |
| prompt_tokens | Integer | | Prompt Token |
| completion_tokens | Integer | | Completion Token |
| total_tokens | Integer | | 总 Token |
| model | String(50) | | 使用的模型 |
| created_at | DateTime | DEFAULT now() | 创建时间 |

### SearchIndex（搜索索引记录）

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | Integer | PK, AUTO | 主键 |
| index_name | String(100) | NOT NULL | ES 索引名 |
| content_type | String(50) | NOT NULL | blog / project / news |
| content_id | String(36) | NOT NULL | 内容 ID |
| is_indexed | Boolean | DEFAULT FALSE | 是否已索引 |
| index_error | Text | | 索引错误 |
| is_vectorized | Boolean | DEFAULT FALSE | 是否已向量化 |
| vector_error | Text | | 向量化错误 |
| created_at | DateTime | DEFAULT now() | 创建时间 |
| updated_at | DateTime | DEFAULT now(), ON UPDATE | 更新时间 |
| indexed_at | DateTime | | 索引时间 |
| vectorized_at | DateTime | | 向量化时间 |

### SearchSuggestion（搜索建议）

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | Integer | PK, AUTO | 主键 |
| keyword | String(200) | NOT NULL | 关键词 |
| category | String(50) | | 分类 |
| search_count | Integer | DEFAULT 0 | 搜索次数 |
| click_count | Integer | DEFAULT 0 | 点击次数 |
| source | String(50) | DEFAULT 'user' | 来源: user / admin / auto |
| is_active | Boolean | DEFAULT TRUE | 是否启用 |
| created_at | DateTime | DEFAULT now() | 创建时间 |
| updated_at | DateTime | DEFAULT now(), ON UPDATE | 更新时间 |
| last_searched_at | DateTime | | 最后搜索时间 |

---

## 8. 微信发布模块

> ⏳ 计划中，尚未实现

### WeChatAccount（微信账号配置）

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | Integer | PK, AUTO | 主键 |
| name | String(100) | NOT NULL | 账号名称 |
| app_id | String(100) | NOT NULL, UNIQUE | 微信 AppID |
| app_secret | String(200) | NOT NULL | 微信 AppSecret (加密) |
| access_token | String(500) | | 当前 AccessToken |
| token_expires_at | DateTime | | Token 过期时间 |
| is_active | Boolean | DEFAULT TRUE | 是否启用 |
| created_at | DateTime | DEFAULT now() | 创建时间 |
| updated_at | DateTime | DEFAULT now(), ON UPDATE | 更新时间 |

### WeChatDraft（微信草稿）

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | Integer | PK, AUTO | 主键 |
| account_id | Integer | FK → wechat_accounts.id | 账号 ID |
| article_id | Integer | FK → news_articles.id | 关联文章 |
| title | String(200) | NOT NULL | 草稿标题 |
| content | Text | NOT NULL | HTML 内容 |
| cover_media_id | String(100) | | 封面素材 ID |
| wechat_media_id | String(100) | | 微信素材 ID |
| status | String(20) | DEFAULT 'draft' | draft / scheduled / published / failed / recalled |
| scheduled_at | DateTime | | 定时发布时间 |
| published_at | DateTime | | 实际发布时间 |
| retry_count | Integer | DEFAULT 0 | 重试次数 |
| error_message | Text | | 错误信息 |
| created_at | DateTime | DEFAULT now() | 创建时间 |
| updated_at | DateTime | DEFAULT now(), ON UPDATE | 更新时间 |

---

## 9. MCP 集成模块

### MCPServerConfig（MCP Server 配置）

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | Integer | PK, AUTO | 主键 |
| name | String(100) | NOT NULL | Server 名称 |
| description | Text | | 描述 |
| transport_type | Enum(TransportType) | NOT NULL | stdio / http / sse |
| command | Text | | StdIO 命令 |
| url | String(500) | | HTTP/SSE URL |
| env_vars | JSON | | 环境变量 |
| auth_type | Enum(AuthType) | DEFAULT NONE | none / bearer_token / api_key / basic_auth |
| auth_config | JSON | | 认证配置 |
| status | Enum(ServerStatus) | DEFAULT INACTIVE | active / inactive / error / connecting |
| is_enabled | Boolean | DEFAULT TRUE | 是否启用 |
| total_tools | Integer | DEFAULT 0 | 工具总数 |
| last_health_check | DateTime | | 最后健康检查 |
| last_error | Text | | 最后错误 |
| created_at | DateTime | DEFAULT now() | 创建时间 |
| updated_at | DateTime | DEFAULT now(), ON UPDATE | 更新时间 |

**关系**:
- `tools` → MCPToolRegistration (one-to-many, cascade delete)
- `call_logs` → MCPToolCallLog (one-to-many, cascade delete)

### MCPToolRegistration（MCP 工具注册）

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | Integer | PK, AUTO | 主键 |
| server_id | Integer | FK → mcp_server_configs.id, CASCADE | Server ID |
| tool_name | String(200) | NOT NULL | 工具名称 |
| tool_description | Text | | 工具描述 |
| tool_schema | JSON | NOT NULL | 工具 JSON Schema |
| is_cached | Boolean | DEFAULT TRUE | 是否已缓存 |
| cache_expires_at | DateTime | | 缓存过期时间 |
| is_active | Boolean | DEFAULT TRUE | 是否活跃 |
| call_count | Integer | DEFAULT 0 | 调用次数 |
| success_count | Integer | DEFAULT 0 | 成功次数 |
| error_count | Integer | DEFAULT 0 | 错误次数 |
| avg_latency_ms | Integer | | 平均延迟 |
| discovered_at | DateTime | DEFAULT now() | 发现时间 |
| updated_at | DateTime | DEFAULT now(), ON UPDATE | 更新时间 |

### MCPToolCallLog（MCP 工具调用日志）

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | Integer | PK, AUTO | 主键 |
| server_id | Integer | FK → mcp_server_configs.id, CASCADE | Server ID |
| tool_id | Integer | FK → mcp_tool_registrations.id, SET NULL | 工具 ID |
| tool_name | String(200) | NOT NULL | 工具名称 |
| parameters | JSON | | 调用参数 |
| result | JSON | | 调用结果 |
| error_message | Text | | 错误信息 |
| status | String(20) | NOT NULL | success / error / timeout |
| latency_ms | Integer | NOT NULL | 延迟 (ms) |
| trace_id | String(100) | | 追踪 ID |
| created_at | DateTime | DEFAULT now() | 创建时间 |

---

## 10. 额度管理模块

### QuotaUsage（额度使用记录）

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | Integer | PK, AUTO | 主键 |
| user_id | String(100) | NOT NULL | 用户 ID |
| role | String(50) | NOT NULL | 用户角色 |
| tokens_used | Integer | DEFAULT 0 | Token 使用量 |
| request_count | Integer | DEFAULT 0 | 请求次数 |
| usage_date | DateTime | NOT NULL, INDEX | 使用日期 |
| created_at | DateTime | DEFAULT now() | 创建时间 |
| updated_at | DateTime | DEFAULT now(), ON UPDATE | 更新时间 |

**索引**: `idx_user_date (user_id, usage_date)`

---

## 11. ER 关系图

```
┌──────────┐       ┌──────────┐       ┌──────────┐
│   User   │       │ Category │       │   Tag    │
└────┬─────┘       └────┬─────┘       └────┬─────┘
     │ 1                │ 1                │ N
     │                  │                  │
     │ N                │ N           ┌────┴─────┐
     ▼                  ▼            │ BlogTag  │
┌──────────┐       ┌──────────┐     │ (M:N)    │
│   Blog   │◄──────┤   Blog   │◄────┤          │
│          │ M:N   │          │     └──────────┘
└──────────┘       └──────────┘
     │
     │ 1 (created_by)
     │
     │ N
     ▼
┌──────────┐       ┌──────────┐       ┌──────────┐
│ Project  │       │   Page   │       │   File   │
└──────────┘       └──────────┘       └──────────┘

┌─────────────┐       ┌──────────────┐
│ NewsSource  │───1:N─│ NewsArticle  │
└─────────────┘       └──────────────┘

┌─────────────────┐       ┌──────────────────┐
│ PromptTemplate  │       │ AIModelConfig    │
└─────────────────┘       └──────────────────┘

┌──────────┐       ┌────────────────────┐       ┌─────────────────────────┐
│ Workflow │───1:N─│ WorkflowExecution  │───1:N─│ WorkflowNodeExecution   │
└──────────┘       └────────────────────┘       └─────────────────────────┘

┌──────────────┐       ┌─────────────┐
│SearchSession │───1:N─│ ChatMessage │
└──────────────┘       └─────────────┘

┌────────────────┐       ┌──────────────────────┐       ┌──────────────────┐
│MCPServerConfig │───1:N─│ MCPToolRegistration  │───1:N─│ MCPToolCallLog   │
└────────────────┘       └──────────────────────┘       └──────────────────┘

┌────────────┐
│ QuotaUsage │  (独立表，按 user_id + usage_date 查询)
└────────────┘
```
