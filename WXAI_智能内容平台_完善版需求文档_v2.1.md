# WXAI 智能内容平台 — 完善版需求文档

**版本**: v2.1 (Refined)  
**日期**: 2026-07-03  
**技术栈**: Python 3.12, FastAPI 0.128.0, LangChain 1.3.x LTS, LangGraph 1.2.x LTS, PostgreSQL 16, Elasticsearch 8.19.13, Celery 5.6.x

---

## 1. 项目概述

### 1.1 背景

本项目是一个集公众号文章发布、个人博客管理、Agent智能代理于一体的综合性内容平台。项目整合三个核心功能：

1. **公众号文章发布**：基于 LangChain/LangGraph 的多代理新闻采集、AI处理、微信公众号自动发布
2. **个人博客管理**：博客文章的创建、编辑、发布、展示，支持 Markdown 编辑和分类标签
3. **Agent 智能代理**：基于 LangGraph 的智能工作流编排，支持自定义工具和技能，通过 MCP 协议标准化接入外部工具

### 1.2 目标

构建一个高可用、可扩展的智能内容平台，实现从多源新闻采集、AI智能处理到微信公众号自动发布的完整闭环，同时提供个人网站展示、内容管理、AI对话等综合功能。

### 1.3 核心指标

| 指标 | 目标值 | 监控方式 |
|------|--------|----------|
| 系统可用性 | ≥ 99.9% | Uptime Kuma / Prometheus |
| 新闻采集延迟 | ≤ 5 分钟（关键词触发后） | 工作流执行时间追踪 |
| AI 内容生成准确率 | ≥ 90%（人工抽样评估） | 人工审核评分 + 自动评估 |
| 微信发布成功率 | ≥ 99.5%（含自动重试） | 发布状态追踪 + 告警 |
| 单节点并发处理 | ≥ 50 条新闻/分钟 | Celery Worker 吞吐量 |
| API 响应时间 (P99) | ≤ 500ms | Prometheus histogram |
| LLM 调用 P99 延迟 | ≤ 15 秒 | OpenTelemetry tracing |

---

## 2. 功能需求

### 2.1 新闻采集模块 (News Crawler)

#### FR-CR-001: 多源新闻采集
- **描述**: 支持从多个新闻源并行采集内容
- **优先级**: P0
- **验收标准**:
  - 支持 RSS、API、网页抓取三种采集方式
  - 支持配置化添加新数据源（无需改代码，通过 Admin 界面配置）
  - 并发采集 ≥ 5 个源，单源延迟 ≤ 30 秒
  - 自动去重（基于 URL + 标题相似度，使用 SimHash/MinHash 算法）
  - 采集失败自动重试（指数退避，最多 3 次）
  - 支持采集结果实时推送到消息队列

#### FR-CR-002: 关键词驱动采集
- **描述**: 用户配置关键词，系统自动监控并采集相关新闻
- **优先级**: P0
- **验收标准**:
  - 支持布尔表达式（AND/OR/NOT）和正则匹配
  - 支持同义词扩展（基于 WordNet / 自定义词库）
  - 采集频率可配置（实时/每15分钟/每小时/每天/自定义 cron）
  - 关键词命中准确率 ≥ 85%（通过 BM25 评分 + 语义匹配）
  - 支持关键词组管理（按主题分组）
  - 命中内容自动触发 LangGraph 工作流

#### FR-CR-003: 动态内容渲染
- **描述**: 支持 JavaScript 渲染的 SPA 页面采集
- **优先级**: P1
- **验收标准**:
  - 使用 Playwright 处理动态页面（支持 stealth 模式绕过检测）
  - 支持登录态采集（Cookie/Session/LocalStorage）
  - 反爬虫策略：User-Agent 轮换、请求间隔抖动（1-5秒随机）、代理池（支持 HTTP/SOCKS5）
  - 支持 CAPTCHA 自动识别（集成 2captcha 等服务，可选）
  - 页面加载超时控制（默认 30 秒，可配置）

#### FR-CR-004: 内容清洗与结构化
- **描述**: 将原始 HTML 转换为结构化 Markdown
- **优先级**: P0
- **验收标准**:
  - 自动提取：标题、正文、作者、发布时间、图片、摘要
  - 移除广告、导航、评论、页脚等噪声内容（基于 Readability / trafilatura）
  - 输出标准 Markdown 格式（GFM 兼容）
  - 图片自动下载并转存至对象存储（MinIO / S3），生成 CDN 友好 URL
  - 支持中文排版优化（自动添加空格、标点修正）
  - 保留原文链接作为引用来源

---

### 2.2 AI 内容处理模块 (AI Processor)

#### FR-AI-001: 动态 Prompt 模板系统
- **描述**: 基于 Jinja2 的 Prompt 模板引擎，支持变量注入和版本管理
- **优先级**: P0
- **验收标准**:
  - 支持系统提示、用户提示、少样本示例分离（遵循 OpenAI / Anthropic 消息格式）
  - 模板版本管理（支持 A/B 测试，保留历史版本）
  - 变量类型校验（Pydantic v2 Schema，运行时校验）
  - 模板热更新（无需重启服务，通过 Admin 界面实时生效）
  - 支持模板嵌套和宏定义
  - 模板渲染性能：≤ 10ms（缓存编译后的模板）

#### FR-AI-002: 多模型智能路由
- **描述**: 根据任务类型和模型健康状态自动选择 LLM
- **优先级**: P0
- **验收标准**:
  - 支持模型列表：OpenAI GPT-4o / GPT-4o-mini、Claude 3.5 Sonnet / Haiku、本地模型（通过 vLLM / Ollama）
  - 主模型故障自动切换备用模型（故障转移时间 ≤ 5 秒，基于 circuit breaker 模式）
  - 模型健康状态实时监控：延迟、成功率、Token 消耗、RPM/TPM 使用率
  - 支持按成本/质量/速度策略路由（可配置优先级权重）
  - 支持模型配额管理（防止单模型超支）
  - 支持流式响应和批量请求

#### FR-AI-003: 新闻内容生成
- **描述**: AI 生成微信公众号风格的图文内容
- **优先级**: P0
- **验收标准**:
  - 输入：原始新闻 Markdown + 风格配置（语气、长度、受众）
  - 输出：结构化 JSON（Pydantic 校验）
    ```json
    {
      "summary": "200字以内摘要",
      "key_points": ["核心观点1", "核心观点2", "核心观点3"],
      "titles": ["标题1", "标题2", "标题3"],
      "content": "完整正文（Markdown）",
      "tags": ["标签1", "标签2"],
      "sentiment": "positive|neutral|negative",
      "suggested_cover_prompt": "封面图生成提示词"
    }
    ```
  - 支持 Few-shot 学习（从历史优秀文章中学习风格）
  - 支持内容长度控制（短/中/长，对应 500/1500/3000 字）
  - 生成时间 ≤ 30 秒（GPT-4o 级别模型）

#### FR-AI-004: 内容安全审核
- **描述**: 自动检测并拦截违规内容
- **优先级**: P0
- **验收标准**:
  - 检测维度：政治敏感、虚假信息、侵权、广告违规、暴力色情
  - 审核结果：通过 / 警告 / 拒绝（含具体原因和置信度）
  - 高风险内容自动进入人工审核队列（Admin 界面标记）
  - 审核准确率 ≥ 95%（AI 审核 + 敏感词库双层校验）
  - 支持自定义敏感词库和规则
  - 审核日志完整保留（用于审计和模型优化）

#### FR-AI-005: RAG 知识增强
- **描述**: 基于向量数据库的历史内容检索增强生成
- **优先级**: P1
- **验收标准**:
  - 支持历史文章语义检索（Elasticsearch dense_vector + BM25 混合检索）
  - 自动关联相似主题历史内容（相似度阈值可配置）
  - 避免内容重复（相似度 > 0.85 时提示改写建议）
  - 支持检索结果溯源（显示引用来源文章）
  - 向量索引自动更新（文章发布/更新时同步）

---

### 2.3 工作流编排模块 (Workflow Engine)

#### FR-WF-001: LangGraph 状态机工作流
- **描述**: 使用 LangGraph 1.2.x 构建可持久化的 Agent 工作流
- **优先级**: P0
- **验收标准**:
  - 工作流节点：规划(Planner) → 采集(Crawler) → 处理(Processor) → 格式化(Formatter) → 审核(Reviewer) → 发布(Publisher)
  - 支持节点级重试（最多 3 次，指数退避：1s, 2s, 4s）
  - 支持人工审核中断（Human-in-the-loop，Admin 界面审批）
  - 工作流状态持久化到 PostgreSQL（通过 LangGraph PostgresSaver，支持断点续传）
  - 支持工作流实例查询（按状态、时间范围筛选）
  - 支持工作流模板定义和复用

#### FR-WF-002: 可视化工作流监控
- **描述**: 实时查看工作流执行状态
- **优先级**: P1
- **验收标准**:
  - 显示当前执行节点、状态、耗时、输入输出摘要
  - 支持手动触发/暂停/终止工作流
  - 历史执行记录查询（支持筛选、分页、导出）
  - 工作流执行 DAG 可视化（Mermaid / 自定义组件）
  - 异常节点高亮和错误详情展示

---

### 2.4 微信发布模块 (WeChat Publisher)

#### FR-WX-001: 草稿箱管理
- **描述**: 自动将生成内容保存至微信公众号草稿箱
- **优先级**: P0
- **验收标准**:
  - Markdown 自动转换为微信兼容 HTML（内联样式，支持微信特殊标签）
  - 支持自定义 CSS 样式模板（多种预设主题）
  - 封面图自动上传并关联（支持 AI 生成封面图）
  - 草稿箱列表同步（增删改查，与微信 API 双向同步）
  - 支持草稿预览（生成临时预览链接）
  - 标题长度校验（≤ 64 字节 UTF-8）
  - 正文图片自动压缩（≤ 2MB，格式转换）

#### FR-WX-002: 定时发布
- **描述**: 支持预设发布时间自动推送
- **优先级**: P1
- **验收标准**:
  - 支持 cron 表达式配置和可视化时间选择器
  - 发布前 30 分钟可取消（状态：scheduled → cancelled）
  - 发布失败自动重试（最多 5 次，间隔指数增长：5min, 15min, 30min, 1h, 2h）
  - 发布状态实时推送（Webhook / SSE / 邮件通知）
  - 支持群发和按标签分组发布
  - 发布队列管理（优先级、并发控制）

#### FR-WX-003: 发布状态追踪
- **描述**: 追踪文章从草稿到发布的完整状态
- **优先级**: P1
- **验收标准**:
  - 状态流转：草稿 → 审核中 → 待发布 → 发布中 → 已发布 / 失败 / 已撤回
  - 微信 API 限流自动处理（429 错误等待后重试，使用令牌桶算法）
  - 发布结果回调通知（成功/失败详情）
  - 支持已发布文章修改（生成新草稿）
  - 发布历史统计（按日/周/月）

---

### 2.5 MCP 集成模块 (MCP Integration)

#### FR-MCP-001: MCP Client 管理
- **描述**: 标准化接入第三方 MCP Server
- **优先级**: P0
- **验收标准**:
  - 支持 StdIO 和 Streamable HTTP(SSE) 两种传输协议
  - MCP Server 自动发现与工具注册（通过 `tools/list` 端点）
  - 工具调用超时控制（默认 30 秒，可配置）
  - 支持多 Server 并发连接（连接池管理）
  - 支持 OAuth 2.1 认证（企业级场景）
  - 工具调用日志完整记录（参数、结果、耗时、错误）
  - 支持 MCP Server 健康检查和自动重连

#### FR-MCP-002: 内置 MCP Server
- **描述**: 提供新闻数据源 MCP Server 示例
- **优先级**: P1
- **验收标准**:
  - 实现天气查询 MCP Server（示例，基于 OpenWeatherMap API）
  - 实现股票数据 MCP Server（示例，基于 Yahoo Finance / Alpha Vantage）
  - Server 独立部署，通过配置接入主系统
  - 遵循 MCP 协议规范（JSON-RPC 2.0）
  - 支持 tools、resources、prompts 三种原语
  - 提供 Server 开发 SDK 和文档

---

### 2.6 内容管理模块 (Content Management)

#### FR-CM-001: 博客管理
- **描述**: 博客文章的完整生命周期管理
- **优先级**: P0
- **验收标准**:
  - CRUD 操作（创建、读取、更新、删除、软删除）
  - 支持草稿/发布/归档状态切换
  - 支持分类（Category）和标签（Tag）管理（多对多关系）
  - 支持封面图上传（自动裁剪、压缩、WebP 转换）
  - 自动计算阅读时间（基于中文字符 300 字/分钟，英文 200 词/分钟）
  - 支持 Markdown 编辑（实时预览、语法高亮、图片拖拽上传）
  - 支持文章系列（Series）和关联文章推荐
  - SEO 元数据管理（title, description, keywords, OG tags）

#### FR-CM-002: 项目管理
- **描述**: 个人项目作品展示管理
- **优先级**: P0
- **验收标准**:
  - CRUD 操作
  - 支持项目技术栈标签（自动从 GitHub API 获取）
  - 支持 GitHub 和 Demo 链接（自动验证链接有效性）
  - 支持项目封面图和视频展示
  - 支持精选/置顶功能（最多 3 个置顶）
  - 支持排序权重（手动拖拽排序）
  - 支持项目时间线（开始时间、完成时间、当前状态）

#### FR-CM-003: 页面管理
- **描述**: 网站静态页面内容管理
- **优先级**: P1
- **验收标准**:
  - 支持首页、关于、经历、联系等页面
  - 内容存储为 JSONB 格式（Schema 校验）
  - 支持实时编辑和预览（WYSIWYG + JSON 编辑器）
  - 支持页面版本历史
  - 支持自定义页面路由和 SEO 设置

#### FR-CM-004: 文件管理
- **描述**: 文件上传、存储和管理
- **优先级**: P0
- **验收标准**:
  - 支持多文件上传（拖拽、批量）
  - 文件类型校验（白名单：图片 jpg/png/webp/gif, 文档 pdf/md/txt, 代码文件）
  - 文件大小限制（可配置，默认图片 10MB，文档 50MB）
  - 自动生成预签名 URL（MinIO / S3，过期时间可配置）
  - 支持文件删除和下载（权限校验）
  - 图片自动生成多尺寸缩略图（thumbnail, medium, large）
  - 文件去重（基于内容哈希）

---

### 2.7 用户认证与权限模块 (Authentication & Authorization)

#### FR-AUTH-001: 用户注册与登录
- **描述**: 用户账户管理基础功能
- **优先级**: P0
- **验收标准**:
  - 用户注册（用户名、邮箱、密码，邮箱验证）
  - 用户登录（用户名/邮箱 + 密码，支持记住我）
  - 密码哈希存储（bcrypt，cost factor ≥ 12）
  - JWT Token 认证（Access Token 15 分钟 + Refresh Token 7 天）
  - Token 刷新机制（滑动窗口，Refresh Token 轮换）
  - 支持 OAuth2 第三方登录（GitHub, Google）
  - 登录失败限流（5 次失败后锁定 15 分钟）
  - 支持多设备登录管理（可查看和撤销会话）

#### FR-AUTH-002: 权限管理
- **描述**: 基于角色的访问控制 (RBAC)
- **优先级**: P0
- **验收标准**:
  - 角色定义：超级管理员、管理员、编辑、普通用户
  - 权限检查中间件（FastAPI Dependency）
  - API 级别权限控制（基于资源 + 操作粒度）
  - 前端路由权限控制（与后端权限同步）
  - 支持权限继承和自定义权限组合

#### FR-AUTH-003: 个人中心
- **描述**: 用户个人信息管理
- **优先级**: P1
- **验收标准**:
  - 查看和编辑个人信息（头像、昵称、简介）
  - 修改密码（需验证旧密码）
  - 查看登录历史（IP、时间、设备）
  - 退出登录（撤销当前 Token）
  - API Key 管理（用于第三方接入）

---

### 2.8 搜索模块 (Search)

#### FR-SEARCH-001: 全文搜索
- **描述**: 基于 Elasticsearch 的全文检索
- **优先级**: P0
- **验收标准**:
  - 支持 BM25 算法（默认）和 TF-IDF
  - 支持关键词高亮（HTML 标签包裹）
  - 支持分类/类型筛选（博客、项目、新闻）
  - 支持时间范围筛选（最近一天/一周/一月/自定义）
  - 响应时间 ≤ 200ms（P99）
  - 支持搜索结果排序（相关性、时间、热度）
  - 支持搜索结果分页（cursor-based + offset-based）

#### FR-SEARCH-002: 向量语义搜索
- **描述**: 基于向量嵌入的语义检索
- **优先级**: P1
- **验收标准**:
  - 支持 dense_vector 字段（维度 768/1024/1536，根据模型选择）
  - 支持相似度阈值配置（cosine similarity）
  - 支持混合检索（BM25 + 向量，RRF 融合排序）
  - 支持 RRF 融合排序（Reciprocal Rank Fusion，参数可调）
  - 向量模型可配置（支持本地和远程 embedding 服务）
  - 向量索引增量更新

#### FR-SEARCH-003: 搜索建议
- **描述**: 实时搜索建议和自动补全
- **优先级**: P2
- **验收标准**:
  - 基于标题和标签的短语前缀匹配（edge_ngram）
  - 实时响应（≤ 100ms）
  - 支持热门搜索推荐（基于搜索日志统计）
  - 支持搜索历史（个人维度）

---

### 2.9 AI 对话模块 (AI Chat)

#### FR-CHAT-001: AI 对话
- **描述**: 基于 LangGraph 的智能对话
- **优先级**: P0
- **验收标准**:
  - 支持流式响应（SSE，首字延迟 ≤ 1 秒）
  - 支持 RAG 检索增强（基于博客/项目内容）
  - 支持长短期记忆（短期：会话上下文；长期：用户偏好摘要）
  - 支持多轮对话（上下文窗口管理，自动摘要历史）
  - 响应时间 ≤ 3 秒（非流式完整响应）
  - 支持对话中调用 MCP 工具
  - 支持对话导出（Markdown / JSON）

#### FR-CHAT-002: 会话管理
- **描述**: 对话会话的持久化管理
- **优先级**: P1
- **验收标准**:
  - 会话列表查询（支持搜索、分页）
  - 会话详情查看（完整消息历史）
  - 会话删除（软删除，保留 30 天）
  - 会话重命名
  - 会话历史持久化（PostgreSQL + 消息压缩存储）
  - 支持会话归档

#### FR-CHAT-003: 每日额度管理
- **描述**: 用户每日 AI 调用额度限制
- **优先级**: P1
- **验收标准**:
  - 每日额度配置（按角色区分：管理员无限制，普通用户 50 次/天）
  - 实时额度查询（Redis 计数器）
  - 额度不足提示（友好提示，引导升级）
  - 额度重置机制（每日 UTC 0 点）
  - 额度使用统计（个人维度 Dashboard）

---

### 2.10 前台展示模块 (Public Frontend)

#### FR-FE-001: 首页
- **描述**: 网站首页展示
- **优先级**: P0
- **验收标准**:
  - 个人简介展示（支持 Markdown）
  - 热门文章列表（按阅读量排序，最多 6 篇）
  - 最新文章列表（按发布时间排序，最多 6 篇）
  - 精选项目展示（最多 3 个）
  - 响应式设计（移动端优先，Tailwind CSS）
  - 支持深色模式切换
  - 首屏加载时间 ≤ 1.5 秒（Lighthouse Performance ≥ 90）

#### FR-FE-002: 博客列表与详情
- **描述**: 博客文章展示
- **优先级**: P0
- **验收标准**:
  - 博客列表（分页、分类筛选、标签筛选、搜索）
  - 博客详情（完整内容、目录导航、代码高亮）
  - 相关文章推荐（基于标签和向量相似度）
  - 阅读时间显示
  - Markdown 渲染（支持数学公式、Mermaid 图表）
  - 支持文章分享（微信、Twitter、复制链接）
  - 支持文章收藏（需登录）

#### FR-FE-003: 项目展示
- **描述**: 个人项目作品展示
- **优先级**: P0
- **验收标准**:
  - 项目列表（分类筛选、技术栈筛选）
  - 项目详情（完整描述、技术栈、截图/视频）
  - GitHub 星标数实时显示（API 缓存）
  - Demo 链接跳转

#### FR-FE-004: 搜索页面
- **描述**: 全站搜索功能
- **优先级**: P1
- **验收标准**:
  - 搜索输入框（支持快捷键 / 聚焦）
  - 搜索结果展示（分类标签、高亮、摘要）
  - 分类/类型筛选
  - 搜索结果为空时的友好提示

#### FR-FE-005: 关于页面
- **描述**: 个人信息展示
- **优先级**: P1
- **验收标准**:
  - 个人照片
  - 个人简介（支持 Markdown）
  - 技能标签（可视化展示）
  - 经历时间线
  - 联系方式（邮箱、GitHub、Twitter）
  - 支持简历下载（PDF 生成）

---

### 2.11 后台管理模块 (Admin Backend)

#### FR-ADMIN-001: 仪表盘
- **描述**: 系统概览和统计
- **优先级**: P0
- **验收标准**:
  - 统计卡片（文章数、项目数、用户数、今日访问量）
  - 采集趋势图（最近 7/30 天，ECharts）
  - 任务状态分布（饼图：成功/失败/进行中）
  - 最近活动列表（实时更新，最多 50 条）
  - 系统健康状态（数据库、Redis、ES、LLM 连接状态）

#### FR-ADMIN-002: 数据源管理
- **描述**: 新闻采集源配置
- **优先级**: P0
- **验收标准**:
  - CRUD 操作
  - 采集规则配置（URL 模式、选择器、编码、请求头）
  - 采集状态监控（上次采集时间、成功率、最近错误）
  - 健康状态显示（在线/离线/异常）
  - 支持手动触发采集测试
  - 支持导入/导出数据源配置（JSON）

#### FR-ADMIN-003: 文章管理
- **描述**: 采集文章管理
- **优先级**: P0
- **验收标准**:
  - 文章列表（筛选、分页、批量操作）
  - 文章详情查看（原始内容、处理内容、元数据）
  - AI 处理进度显示（工作流状态、节点耗时）
  - 发布状态管理（手动发布、撤销发布）
  - 支持文章编辑（Markdown 编辑器）

#### FR-ADMIN-004: 任务管理
- **描述**: 采集和发布任务管理
- **优先级**: P0
- **验收标准**:
  - 任务列表（Celery 任务状态）
  - 工作流状态图（DAG 可视化）
  - 执行日志查看（结构化日志，支持关键词搜索）
  - 手动重试（失败任务一键重试）
  - 任务优先级调整

#### FR-ADMIN-005: Prompt 模板管理
- **描述**: Prompt 模板配置
- **优先级**: P1
- **验收标准**:
  - 模板编辑器（语法高亮、实时预览）
  - 版本历史（Diff 对比、回滚）
  - 效果测试（输入变量，查看渲染结果）
  - 变量提示（自动补全、类型提示）
  - 模板分类管理

#### FR-ADMIN-006: Skills 管理
- **描述**: Agent 工具管理
- **优先级**: P1
- **验收标准**:
  - 工具列表（名称、描述、状态、调用次数）
  - 权限配置（角色可见性）
  - 调用统计（按日/周/月，成功率、平均耗时）
  - 在线测试（输入参数，查看执行结果）
  - MCP Server 关联管理

#### FR-ADMIN-007: 微信发布管理
- **描述**: 微信公众号发布配置
- **优先级**: P0
- **验收标准**:
  - 草稿箱列表（同步微信状态）
  - 定时发布配置（日历视图）
  - 发布状态追踪（时间线展示）
  - 发布历史（统计、导出）
  - 微信账号配置（AppID、AppSecret、Token 刷新）

#### FR-ADMIN-008: MCP 管理
- **描述**: MCP Server 管理
- **优先级**: P1
- **验收标准**:
  - Server 列表（名称、传输协议、状态、工具数）
  - 工具注册（自动发现 + 手动配置）
  - 调用日志（筛选、导出）
  - 健康监控（连接状态、响应时间）
  - Server 配置编辑（JSON 配置）

#### FR-ADMIN-009: 系统设置
- **描述**: 系统配置管理
- **优先级**: P1
- **验收标准**:
  - LLM 配置（模型列表、API Key、路由策略）
  - 数据库配置（连接池、备份策略）
  - 缓存配置（TTL、淘汰策略）
  - 监控配置（告警阈值、通知渠道）
  - 配置变更审计日志

---

## 3. 非功能需求

### 3.1 高可用架构

| 需求编号 | 需求描述 | 实现方案 | 验收标准 |
|----------|----------|----------|----------|
| NFR-HA-001 | 服务无状态化 | FastAPI 应用完全无状态，状态外置 Redis/DB | 任意实例可水平扩展，Session 不依赖本地存储 |
| NFR-HA-002 | 水平扩展 | Docker + 多实例部署 + Nginx 负载均衡 | 支持 ≥ 3 实例，自动健康检查剔除故障节点 |
| NFR-HA-003 | 数据库高可用 | PostgreSQL 主从 + 自动故障转移 (Patroni) | RPO ≤ 1 分钟，RTO ≤ 30 秒 |
| NFR-HA-004 | 缓存高可用 | Redis 哨兵模式 (Sentinel) + 持久化 AOF | 主节点故障自动切换，数据不丢失 |
| NFR-HA-005 | 单点故障消除 | 所有组件至少 2 副本 | 单节点故障不影响服务可用性 |

### 3.2 性能需求

| 需求编号 | 需求描述 | 目标值 | 测试方法 |
|----------|----------|--------|----------|
| NFR-PF-001 | API 响应时间 (P50) | ≤ 100ms | k6 / locust 压测 |
| NFR-PF-002 | API 响应时间 (P99) | ≤ 500ms | k6 / locust 压测 |
| NFR-PF-003 | LLM 调用超时 | ≤ 60 秒（可配置） | 超时自动降级 |
| NFR-PF-004 | 爬虫并发数 | ≥ 5 个源同时采集 | 实际运行监控 |
| NFR-PF-005 | 数据库连接池 | ≥ 20 连接 | SQLAlchemy pool_size + max_overflow |
| NFR-PF-006 | 文件上传速度 | ≥ 10MB/s | 大文件上传测试 |
| NFR-PF-007 | 搜索响应时间 | ≤ 200ms (P99) | Elasticsearch 性能测试 |

### 3.3 安全需求

| 需求编号 | 需求描述 | 实现方案 | 验收标准 |
|----------|----------|----------|----------|
| NFR-SEC-001 | API 认证 | JWT Token + OAuth2 (PKCE) | Token 过期自动刷新，支持撤销 |
| NFR-SEC-002 | 敏感信息加密 | 数据库字段级加密 + 环境变量管理 | AES-256-GCM，密钥轮换机制 |
| NFR-SEC-003 | 内容安全 | AI 审核 + 人工复核 + 敏感词库 | 三层防护，漏检率 ≤ 1% |
| NFR-SEC-004 | 爬虫合规 | 遵守 robots.txt + 请求频率限制 + 用户代理声明 | 尊重目标站点规则，避免法律风险 |
| NFR-SEC-005 | 微信 API 安全 | AccessToken 自动刷新 + 异常告警 + IP 白名单 | Token 泄露自动撤销 |
| NFR-SEC-006 | 输入校验 | Pydantic v2 严格校验 + SQL 注入防护 | 所有接口通过 OWASP ZAP 扫描 |
| NFR-SEC-007 | 文件上传安全 | 文件类型白名单 + 病毒扫描 + 大小限制 | 禁止可执行文件上传 |

### 3.4 可观测性

| 需求编号 | 需求描述 | 实现方案 | 验收标准 |
|----------|----------|----------|----------|
| NFR-OBS-001 | 结构化日志 | structlog + JSON 格式 + 日志级别动态调整 | 所有日志可检索，支持 trace_id 关联 |
| NFR-OBS-002 | 指标监控 | Prometheus + Grafana | 核心指标 Dashboard，告警规则 ≥ 10 条 |
| NFR-OBS-003 | 分布式追踪 | OpenTelemetry + Jaeger/Tempo | 请求全链路追踪，采样率 10% |
| NFR-OBS-004 | 错误追踪 | Sentry 集成 | 实时告警，错误分类，自动 Issue 创建 |
| NFR-OBS-005 | 业务监控 | 文章采集量、生成量、发布成功率 Dashboard | 支持按日/周/月统计，导出报表 |
| NFR-OBS-006 | 健康检查 | /health, /ready, /metrics 端点 | Kubernetes 兼容，探针配置完整 |

---

## 4. 技术架构

### 4.1 系统架构图

```
┌─────────────────────────────────────────────────────────────────────┐
│                         接入层 (Access Layer)                        │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────────────────┐  │
│  │  Nginx/ALB   │  │  Public Web  │  │   Admin Web              │  │
│  │  (负载均衡)    │  │  (Vue 3)     │  │   (Vue 3)                │  │
│  │  SSL/TLS     │  │  TypeScript  │  │   TypeScript             │  │
│  │  Rate Limit  │  │  Tailwind    │  │   Element Plus           │  │
│  └──────────────┘  └──────────────┘  └──────────────────────────┘  │
└─────────────────────────────────────────────────────────────────────┘
                              │
┌─────────────────────────────────────────────────────────────────────┐
│                      应用服务层 (Application Layer)                   │
│  ┌─────────────────────────────────────────────────────────────┐   │
│  │                    FastAPI 0.128 Application Server            │   │
│  │  ┌─────────────┐ ┌─────────────┐ ┌─────────────────────────┐ │   │
│  │  │  News API   │ │ Content API │ │   Admin API             │ │   │
│  │  │  (Async)    │ │  (Async)    │ │   (Async)               │ │   │
│  │  └─────────────┘ └─────────────┘ └─────────────────────────┘ │   │
│  │  ┌─────────────────────────────────────────────────────────┐ │   │
│  │  │              LangGraph 1.2.x Workflow Engine               │   │
│  │  │  ┌─────────┐ ┌─────────┐ ┌─────────┐ ┌─────────────┐ │ │   │
│  │  │  │ Planner │ │ Crawler │ │Processor│ │  Publisher  │ │ │   │
│  │  │  │  Node   │ │  Node   │ │  Node   │ │   Node      │ │ │   │
│  │  │  └─────────┘ └─────────┘ └─────────┘ └─────────────┘ │ │   │
│  │  │  ┌─────────────────────────────────────────────────────┐ │ │   │
│  │  │  │          PostgresSaver (PostgreSQL 16)               │ │ │   │
│  │  │  │  - 工作流状态持久化                                   │ │ │   │
│  │  │  │  - 断点续传                                          │ │ │   │
│  │  │  └─────────────────────────────────────────────────────┘ │ │   │
│  │  └─────────────────────────────────────────────────────────┘ │   │
│  └─────────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────────┘
                              │
┌─────────────────────────────────────────────────────────────────────┐
│              中间件与数据层 (Docker Compose / K8s)                   │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌─────────┐ │
│  │PostgreSQL│ │  Redis   │ │Elasticsearch│ │  MinIO  │ │  Celery │ │
│  │  16      │ │ Sentinel │ │  8.19.13  │ │(对象存储)│ │ Worker  │ │
│  │ 主从+JSONB│ │ 持久化   │ │ 全文+向量  │ │ S3兼容   │ │ 5.6.x   │ │
│  │ Patroni  │ │ AOF+RDB  │ │ 混合检索   │ │          │ │ Beat    │ │
│  └──────────┘ └──────────┘ └──────────┘ └──────────┘ └─────────┘ │
└─────────────────────────────────────────────────────────────────────┘
                              │
┌─────────────────────────────────────────────────────────────────────┐
│                      外部服务层 (External Services)                    │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌─────────┐ │
│  │  OpenAI  │ │  Claude  │ │  WeChat  │ │  News    │ │  MCP    │ │
│  │  GPT-4o  │ │  Sonnet  │ │  Official│ │  Sources │ │  Servers│ │
│  │  API     │ │  API     │ │  API     │ │  (RSS/   │ │ (StdIO/ │ │
│  │          │ │          │ │          │ │  Web)    │ │  HTTP)  │ │
│  └──────────┘ └──────────┘ └──────────┘ └──────────┘ └─────────┘ │
└─────────────────────────────────────────────────────────────────────┘
```

### 4.2 技术选型

| 组件 | 选型 | 版本 | 说明 |
|------|------|------|------|
| 运行时 | Python | 3.12.x | 类型提示完善，性能优化 |
| 包管理 | uv | 0.6.x | 极速依赖解析和安装 |
| Web 框架 | FastAPI | 0.128.0 | 异步高性能，原生 OpenAPI |
| AI 框架 | LangChain | 1.3.11 LTS | 2025年10月GA，稳定承诺 |
| Agent 编排 | LangGraph | 1.2.6 LTS | 状态机工作流，持久化支持 |
| ORM | SQLAlchemy | 2.0.36 | 异步支持，类型安全 |
| 迁移 | Alembic | 1.14+ | 数据库版本管理 |
| 数据库 | PostgreSQL | 16 | 主从 + JSONB + 向量扩展(pgvector可选) |
| 缓存 | Redis | 7.x | 哨兵模式 + 持久化 AOF |
| 向量检索 | Elasticsearch | 8.19.13 | 全文检索 + dense_vector 混合检索 |
| 任务队列 | Celery | 5.6.x | Python 默认任务队列，支持复杂工作流 |
| 定时调度 | Celery Beat | 5.6.x | 内置 cron 支持 |
| 爬虫 | Crawl4AI + Playwright | 0.8.5+ / 1.49+ | 反爬虫检测、代理升级、AI 提取 |
| 微信 SDK | httpx + 自建封装 | 0.28.0 | 直接调用微信 API，灵活可控 |
| MCP | 官方 Python SDK | 1.0+ | Model Context Protocol，标准化工具接入 |
| 对象存储 | MinIO | latest | S3 兼容，本地部署 |
| 监控 | Prometheus + Grafana | latest | 指标采集与可视化 |
| 日志 | structlog | 24.4+ | 结构化 JSON 日志 |
| 追踪 | OpenTelemetry | 1.25+ | 分布式追踪 |
| 部署 | Docker Compose | 2.29+ | 容器化编排（开发/测试环境） |
| 前端 | Vue 3 + TypeScript | 3.5.x / 5.3.x | 响应式 SPA，Vite 构建 |
| UI 组件 | Element Plus / Tailwind | latest | 后台 / 前台样式 |

### 4.3 项目结构

```
wxai/
├── pyproject.toml              # uv 依赖管理
├── README.md
├── docker-compose.yml          # 中间件服务
├── Dockerfile                  # 应用镜像（可选）
├── .env.example                # 环境变量模板
├── alembic/                    # 数据库迁移
│   ├── versions/
│   └── env.py
├── src/
│   └── wxai/
│       ├── __init__.py
│       ├── main.py             # FastAPI 应用入口
│       ├── config.py           # 配置管理 (Pydantic Settings)
│       ├── api/                # API 路由
│       │   ├── __init__.py
│       │   ├── v1/
│       │   │   ├── __init__.py
│       │   │   ├── auth.py
│       │   │   ├── news.py
│       │   │   ├── blog.py
│       │   │   ├── project.py
│       │   │   ├── chat.py
│       │   │   ├── search.py
│       │   │   ├── admin.py
│       │   │   └── wechat.py
│       ├── core/               # 核心模块
│       │   ├── __init__.py
│       │   ├── security.py     # JWT / 密码哈希
│       │   ├── exceptions.py   # 自定义异常
│       │   ├── middleware.py   # 中间件（日志、CORS、限流）
│       │   └── dependencies.py # 依赖注入
│       ├── models/             # SQLAlchemy 模型
│       │   ├── __init__.py
│       │   ├── user.py
│       │   ├── news.py
│       │   ├── blog.py
│       │   ├── project.py
│       │   ├── conversation.py
│       │   └── file.py
│       ├── schemas/            # Pydantic 模型
│       │   ├── __init__.py
│       │   ├── user.py
│       │   ├── news.py
│       │   └── ...
│       ├── services/           # 业务逻辑
│       │   ├── __init__.py
│       │   ├── auth_service.py
│       │   ├── news_service.py
│       │   ├── ai_service.py
│       │   ├── wechat_service.py
│       │   └── search_service.py
│       ├── agents/             # LangGraph Agent
│       │   ├── __init__.py
│       │   ├── workflow.py     # 工作流定义
│       │   ├── nodes.py        # 工作流节点
│       │   ├── prompts.py      # Prompt 模板
│       │   └── tools.py        # Agent 工具
│       ├── crawler/            # 爬虫模块
│       │   ├── __init__.py
│       │   ├── engine.py
│       │   ├── parsers.py
│       │   └── sources.py
│       ├── mcp/                # MCP 集成
│       │   ├── __init__.py
│       │   ├── client.py       # MCP Client
│       │   ├── servers/        # 内置 MCP Servers
│       │   │   ├── weather.py
│       │   │   └── stock.py
│       │   └── registry.py     # 工具注册表
│       ├── tasks/              # Celery 任务
│       │   ├── __init__.py
│       │   ├── celery_app.py   # Celery 应用
│       │   ├── news_tasks.py
│       │   └── wechat_tasks.py
│       ├── search/             # 搜索模块
│       │   ├── __init__.py
│       │   ├── index.py        # 索引管理
│       │   └── query.py        # 查询构建
│       ├── storage/            # 文件存储
│       │   ├── __init__.py
│       │   └── minio_client.py
│       └── utils/              # 工具函数
│           ├── __init__.py
│           ├── datetime.py
│           └── text.py
├── tests/                      # 测试
│   ├── unit/
│   ├── integration/
│   └── conftest.py
└── frontend/                   # 前端项目
    ├── public/
    ├── src/
    └── package.json
```

---

## 5. 数据模型

### 5.1 核心实体

#### 用户 (User)
```python
class User(Base):
    __tablename__ = "users"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    username: Mapped[str] = mapped_column(String(50), unique=True, index=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    role: Mapped[str] = mapped_column(String(20), default="user")  # admin, editor, user
    is_active: Mapped[bool] = mapped_column(default=True)
    is_verified: Mapped[bool] = mapped_column(default=False)
    avatar_url: Mapped[str | None] = mapped_column(String(500))
    bio: Mapped[str | None] = mapped_column(Text)
    daily_ai_quota: Mapped[int] = mapped_column(default=50)
    created_at: Mapped[datetime] = mapped_column(default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        default=func.now(), onupdate=func.now()
    )

    # Relationships
    blogs: Mapped[list["Blog"]] = relationship(back_populates="author")
    conversations: Mapped[list["ConversationContext"]] = relationship(back_populates="user")
```

#### 新闻文章 (NewsArticle)
```python
class NewsArticle(Base):
    __tablename__ = "news_articles"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    title: Mapped[str] = mapped_column(String(500), index=True)
    original_content: Mapped[str] = mapped_column(Text)
    processed_content: Mapped[str | None] = mapped_column(Text)
    html_content: Mapped[str | None] = mapped_column(Text)
    source_url: Mapped[str] = mapped_column(String(2000), index=True)
    source_name: Mapped[str] = mapped_column(String(100), index=True)
    status: Mapped[NewsStatus] = mapped_column(
        default=NewsStatus.PENDING, index=True
    )
    keywords: Mapped[list[str]] = mapped_column(ARRAY(String), default=list)
    ai_summary: Mapped[str | None] = mapped_column(Text)
    ai_titles: Mapped[list[str]] = mapped_column(ARRAY(String), default=list)
    ai_content: Mapped[dict | None] = mapped_column(JSONB)  # 结构化 AI 输出
    wechat_draft_id: Mapped[str | None] = mapped_column(String(100))
    wechat_media_id: Mapped[str | None] = mapped_column(String(100))
    published_at: Mapped[datetime | None] = mapped_column(index=True)
    retry_count: Mapped[int] = mapped_column(default=0)
    workflow_state: Mapped[dict] = mapped_column(JSONB, default=dict)  # LangGraph 状态
    metadata: Mapped[dict] = mapped_column(JSONB, default=dict)
    created_at: Mapped[datetime] = mapped_column(default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        default=func.now(), onupdate=func.now()
    )
```

#### 博客 (Blog)
```python
class Blog(Base):
    __tablename__ = "blogs"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    title: Mapped[str] = mapped_column(String(200), index=True)
    slug: Mapped[str] = mapped_column(String(200), unique=True, index=True)
    summary: Mapped[str | None] = mapped_column(String(500))
    content: Mapped[str] = mapped_column(Text)
    category_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("categories.id"), index=True
    )
    tags: Mapped[list[str]] = mapped_column(ARRAY(String), default=list)
    status: Mapped[str] = mapped_column(String(20), default="draft")  # draft, published, archived
    visible: Mapped[bool] = mapped_column(default=True)
    cover_url: Mapped[str | None] = mapped_column(String(500))
    reading_time: Mapped[int] = mapped_column(default=0)
    view_count: Mapped[int] = mapped_column(default=0)
    seo_title: Mapped[str | None] = mapped_column(String(200))
    seo_description: Mapped[str | None] = mapped_column(String(500))
    published_at: Mapped[datetime | None] = mapped_column(index=True)
    created_at: Mapped[datetime] = mapped_column(default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        default=func.now(), onupdate=func.now()
    )
    created_by: Mapped[UUID] = mapped_column(ForeignKey("users.id"), index=True)

    # Relationships
    author: Mapped["User"] = relationship(back_populates="blogs")
    category: Mapped["Category"] = relationship(back_populates="blogs")
```

#### 项目 (Project)
```python
class Project(Base):
    __tablename__ = "projects"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    title: Mapped[str] = mapped_column(String(200), index=True)
    slug: Mapped[str] = mapped_column(String(200), unique=True, index=True)
    description: Mapped[str] = mapped_column(Text)
    content: Mapped[str] = mapped_column(Text)
    tech_stack: Mapped[list[str]] = mapped_column(ARRAY(String), default=list)
    github_url: Mapped[str | None] = mapped_column(String(500))
    demo_url: Mapped[str | None] = mapped_column(String(500))
    cover_url: Mapped[str | None] = mapped_column(String(500))
    status: Mapped[str] = mapped_column(String(20), default="draft")
    visible: Mapped[bool] = mapped_column(default=True)
    featured: Mapped[bool] = mapped_column(default=False)
    order_index: Mapped[int] = mapped_column(default=0)
    start_date: Mapped[date | None] = mapped_column()
    end_date: Mapped[date | None] = mapped_column()
    published_at: Mapped[datetime | None] = mapped_column(index=True)
    created_at: Mapped[datetime] = mapped_column(default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        default=func.now(), onupdate=func.now()
    )
    created_by: Mapped[UUID] = mapped_column(ForeignKey("users.id"))
```

#### 文件 (File)
```python
class File(Base):
    __tablename__ = "files"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    filename: Mapped[str] = mapped_column(String(255))
    original_filename: Mapped[str] = mapped_column(String(255))
    mime_type: Mapped[str] = mapped_column(String(100))
    file_size: Mapped[int] = mapped_column()  # bytes
    content_hash: Mapped[str] = mapped_column(String(64), index=True)  # SHA-256
    storage_key: Mapped[str] = mapped_column(String(500), unique=True)
    storage_url: Mapped[str] = mapped_column(String(1000))
    thumbnail_urls: Mapped[dict | None] = mapped_column(JSONB)  # {small, medium, large}
    uploaded_by: Mapped[UUID] = mapped_column(ForeignKey("users.id"), index=True)
    created_at: Mapped[datetime] = mapped_column(default=func.now())
```

#### 对话上下文 (ConversationContext)
```python
class ConversationContext(Base):
    __tablename__ = "conversation_contexts"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"), index=True)
    title: Mapped[str] = mapped_column(String(200), default="新对话")
    model: Mapped[str] = mapped_column(String(50), default="gpt-4o")
    is_archived: Mapped[bool] = mapped_column(default=False)
    created_at: Mapped[datetime] = mapped_column(default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        default=func.now(), onupdate=func.now()
    )

    # Relationships
    user: Mapped["User"] = relationship(back_populates="conversations")
    messages: Mapped[list["ConversationMessage"]] = relationship(
        back_populates="context", order_by="ConversationMessage.created_at"
    )
```

#### 对话消息 (ConversationMessage)
```python
class ConversationMessage(Base):
    __tablename__ = "conversation_messages"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    context_id: Mapped[UUID] = mapped_column(
        ForeignKey("conversation_contexts.id"), index=True
    )
    role: Mapped[str] = mapped_column(String(20))  # user, assistant, system, tool
    content: Mapped[str] = mapped_column(Text)
    tool_calls: Mapped[list[dict] | None] = mapped_column(JSONB)
    tool_results: Mapped[list[dict] | None] = mapped_column(JSONB)
    token_count: Mapped[int | None] = mapped_column()  # 用于额度统计
    metadata: Mapped[dict] = mapped_column(JSONB, default=dict)
    created_at: Mapped[datetime] = mapped_column(default=func.now())

    # Relationships
    context: Mapped["ConversationContext"] = relationship(back_populates="messages")
```

#### Prompt 模板 (PromptTemplate)
```python
class PromptTemplate(Base):
    __tablename__ = "prompt_templates"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    name: Mapped[str] = mapped_column(String(100), unique=True, index=True)
    description: Mapped[str | None] = mapped_column(String(500))
    system_prompt: Mapped[str | None] = mapped_column(Text)
    user_prompt: Mapped[str] = mapped_column(Text)
    few_shot_examples: Mapped[list[dict] | None] = mapped_column(JSONB)
    variables_schema: Mapped[dict] = mapped_column(JSONB)  # Pydantic JSON Schema
    version: Mapped[int] = mapped_column(default=1)
    is_active: Mapped[bool] = mapped_column(default=True)
    category: Mapped[str] = mapped_column(String(50), default="general")
    created_by: Mapped[UUID] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        default=func.now(), onupdate=func.now()
    )
```

#### MCP Server 配置 (MCPServer)
```python
class MCPServer(Base):
    __tablename__ = "mcp_servers"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    name: Mapped[str] = mapped_column(String(100), unique=True)
    description: Mapped[str | None] = mapped_column(String(500))
    transport: Mapped[str] = mapped_column(String(20))  # stdio, sse
    command: Mapped[str | None] = mapped_column(String(500))  # stdio 命令
    url: Mapped[str | None] = mapped_column(String(500))  # sse URL
    env_vars: Mapped[dict | None] = mapped_column(JSONB)  # 环境变量
    tools: Mapped[list[dict]] = mapped_column(JSONB, default=list)  # 缓存的工具列表
    is_enabled: Mapped[bool] = mapped_column(default=True)
    health_status: Mapped[str] = mapped_column(String(20), default="unknown")
    last_heartbeat: Mapped[datetime | None] = mapped_column()
    created_at: Mapped[datetime] = mapped_column(default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        default=func.now(), onupdate=func.now()
    )
```

---

## 6. 部署架构

### 6.1 部署原则

- **开发环境**: 全 Docker Compose 部署（应用 + 中间件）
- **测试环境**: 半 Docker 部署（中间件 Docker，应用原生运行）
- **生产环境**: K8s 部署（应用容器化，中间件使用托管服务或 K8s StatefulSet）

### 6.2 Docker Compose 配置（开发/测试）

```yaml
# docker-compose.yml
version: "3.8"

services:
  # PostgreSQL 数据库
  postgres:
    image: postgres:16-alpine
    container_name: wxai-postgres
    environment:
      POSTGRES_USER: ${DB_USER:-wxai}
      POSTGRES_PASSWORD: ${DB_PASSWORD:-wxai}
      POSTGRES_DB: ${DB_NAME:-wxai}
    volumes:
      - postgres_data:/var/lib/postgresql/data
      - ./init-scripts:/docker-entrypoint-initdb.d
    ports:
      - "5432:5432"
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U ${DB_USER:-wxai}"]
      interval: 10s
      timeout: 5s
      retries: 5
    networks:
      - wxai-network

  # Redis 缓存（带持久化）
  redis:
    image: redis:7-alpine
    container_name: wxai-redis
    command: redis-server --appendonly yes --maxmemory 256mb --maxmemory-policy allkeys-lru
    volumes:
      - redis_data:/data
    ports:
      - "6379:6379"
    healthcheck:
      test: ["CMD", "redis-cli", "ping"]
      interval: 10s
      timeout: 5s
      retries: 5
    networks:
      - wxai-network

  # Elasticsearch
  elasticsearch:
    image: elasticsearch:8.19.13
    container_name: wxai-elasticsearch
    environment:
      - discovery.type=single-node
      - xpack.security.enabled=false
      - "ES_JAVA_OPTS=-Xms512m -Xmx512m"
    volumes:
      - es_data:/usr/share/elasticsearch/data
    ports:
      - "9200:9200"
    healthcheck:
      test: ["CMD-SHELL", "curl -f http://localhost:9200/_cluster/health || exit 1"]
      interval: 10s
      timeout: 5s
      retries: 5
    networks:
      - wxai-network

  # MinIO 对象存储
  minio:
    image: minio/minio:latest
    container_name: wxai-minio
    command: server /data --console-address ":9001"
    environment:
      MINIO_ROOT_USER: ${MINIO_USER:-minioadmin}
      MINIO_ROOT_PASSWORD: ${MINIO_PASSWORD:-minioadmin}
    volumes:
      - minio_data:/data
    ports:
      - "9000:9000"
      - "9001:9001"
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:9000/minio/health/live"]
      interval: 10s
      timeout: 5s
      retries: 5
    networks:
      - wxai-network

  # 创建 MinIO Bucket
  minio-init:
    image: minio/mc:latest
    depends_on:
      minio:
        condition: service_healthy
    entrypoint: >
      /bin/sh -c "
      mc alias set local http://minio:9000 ${MINIO_USER:-minioadmin} ${MINIO_PASSWORD:-minioadmin};
      mc mb local/wxai-uploads || true;
      mc anonymous set download local/wxai-uploads || true;
      exit 0;
      "
    networks:
      - wxai-network

  # Celery Worker
  worker:
    build:
      context: .
      dockerfile: Dockerfile.worker
    container_name: wxai-worker
    command: celery -A wxai.tasks.celery_app worker --loglevel=info --concurrency=4 -Q default,news,wechat
    environment:
      - CELERY_BROKER_URL=redis://redis:6379/2
      - CELERY_RESULT_BACKEND=redis://redis:6379/3
      - DATABASE_URL=postgresql+asyncpg://${DB_USER:-wxai}:${DB_PASSWORD:-wxai}@postgres:5432/${DB_NAME:-wxai}
      - REDIS_URL=redis://redis:6379/1
    volumes:
      - .:/app
    depends_on:
      postgres:
        condition: service_healthy
      redis:
        condition: service_healthy
    networks:
      - wxai-network

  # Celery Beat（定时任务调度）
  beat:
    build:
      context: .
      dockerfile: Dockerfile.worker
    container_name: wxai-beat
    command: celery -A wxai.tasks.celery_app beat --loglevel=info
    environment:
      - CELERY_BROKER_URL=redis://redis:6379/2
      - DATABASE_URL=postgresql+asyncpg://${DB_USER:-wxai}:${DB_PASSWORD:-wxai}@postgres:5432/${DB_NAME:-wxai}
    volumes:
      - .:/app
    depends_on:
      - worker
    networks:
      - wxai-network

  # Flower（Celery 监控）
  flower:
    image: mher/flower:latest
    container_name: wxai-flower
    environment:
      - CELERY_BROKER_URL=redis://redis:6379/2
      - FLOWER_PORT=5555
    ports:
      - "5555:5555"
    depends_on:
      - redis
    networks:
      - wxai-network

volumes:
  postgres_data:
  redis_data:
  es_data:
  minio_data:

networks:
  wxai-network:
    driver: bridge
```

### 6.3 本地部署

**1. 启动中间件服务**：
```bash
docker-compose up -d postgres redis elasticsearch minio
```

**2. 初始化数据库**：
```bash
# 创建虚拟环境
uv venv
source .venv/bin/activate

# 安装依赖
uv sync

# 运行迁移
alembic upgrade head

# 初始化数据（管理员账号、默认配置）
python -m wxai.scripts.init_data
```

**3. 启动应用服务**：
```bash
# 开发环境（热重载）
uv run fastapi dev src/wxai/main.py --host 0.0.0.0 --port 8000

# 或传统方式
python -m uvicorn wxai.main:app --host 0.0.0.0 --port 8000 --reload
```

**4. 启动 Celery 任务**：
```bash
# Worker（处理默认队列、新闻队列、微信队列）
celery -A wxai.tasks.celery_app worker --loglevel=info --concurrency=4 \
  -Q default,news,wechat -n worker@%h

# Beat（定时任务调度）
celery -A wxai.tasks.celery_app beat --loglevel=info

# Flower 监控（可选）
celery -A wxai.tasks.celery_app flower --port=5555
```

**5. 启动前端服务**：
```bash
cd frontend
npm install
npm run dev  # 开发服务器
```

### 6.4 生产部署（K8s 建议）

```yaml
# 生产环境关键配置建议
# - 使用 Helm Chart 管理
# - PostgreSQL: 使用 CloudNativePG 或托管 RDS
# - Redis: 使用 Redis Cluster 或托管 ElastiCache
# - Elasticsearch: 使用 ECK 或托管服务
# - MinIO: 使用 S3 兼容对象存储（AWS S3 / 阿里云 OSS）
# - FastAPI: 3+ 副本，HPA 自动扩缩容
# - Celery Worker: 独立部署，按队列分片
```

---

## 7. 开发计划

| 阶段 | 周期 | 里程碑 | 交付物 | 关键风险 |
|------|------|--------|--------|----------|
| **Phase 1** | 2周 | 基础架构 | 项目骨架、环境配置、数据库迁移、CI/CD | 依赖版本冲突 |
| **Phase 2** | 3周 | 核心引擎 | 爬虫引擎、LangGraph 工作流、Prompt 系统 | 微信 API 调试复杂 |
| **Phase 3** | 2周 | AI 集成 | 多模型路由、内容生成、安全审核 | LLM API 成本 |
| **Phase 4** | 2周 | 微信集成 | 草稿管理、HTML 转换、发布流程 | 微信审核规则变化 |
| **Phase 5** | 2周 | 内容管理 | 博客、项目、文件管理 | 文件存储性能 |
| **Phase 6** | 2周 | 搜索对话 | Elasticsearch 集成、AI 对话 | ES 索引设计 |
| **Phase 7** | 2周 | 前端开发 | 前台展示、后台管理 | 前后端联调 |
| **Phase 8** | 2周 | MCP 集成 | MCP Client/Server、第三方数据源 | MCP 协议兼容性 |
| **Phase 9** | 1周 | 测试优化 | 集成测试、性能优化、文档更新 | 时间紧张 |

**总计**: 18 周（约 4.5 个月）

---

## 8. 风险与应对

| 风险 | 影响 | 概率 | 应对措施 | 责任人 |
|------|------|------|----------|--------|
| LangChain 1.x 兼容性问题 | 高 | 低 | 使用 LTS 版本，锁定依赖版本，关注官方迁移指南 | 架构师 |
| 微信 API 限流/变更 | 高 | 中 | 实现指数退避重试，订阅官方变更通知，预留适配层 | 后端开发 |
| 新闻源反爬升级 | 中 | 高 | 代理池轮换、请求间隔抖动、多 UA、Crawl4AI 反检测 | 爬虫开发 |
| LLM API 成本超支 | 中 | 中 | Token 用量监控、本地模型降级方案、每日配额限制 | AI 开发 |
| 内容审核漏检 | 高 | 低 | AI + 人工双审，敏感词库持续更新，审核日志审计 | 安全负责人 |
| Elasticsearch 性能问题 | 中 | 中 | 索引优化、分片策略、缓存机制、定期重建索引 | 后端开发 |
| MCP 协议版本迭代 | 中 | 中 | 封装 MCP Client 适配层，关注官方 Roadmap | 架构师 |
| 数据安全泄露 | 高 | 低 | 加密存储、最小权限原则、定期安全审计 | 安全负责人 |

---

## 9. 附录

### 9.1 术语表

| 术语 | 说明 |
|------|------|
| LTS | Long Term Support，长期支持版本 |
| MCP | Model Context Protocol，模型上下文协议（Anthropic 2024 开源，2026 年已成为事实标准） |
| RAG | Retrieval-Augmented Generation，检索增强生成 |
| BM25 | BM25 算法，文本检索排序算法 |
| RRF | Reciprocal Rank Fusion，倒数排名融合 |
| SSE | Server-Sent Events，服务器推送事件 |
| HPA | Horizontal Pod Autoscaler，Kubernetes 水平自动扩缩容 |
| RPO | Recovery Point Objective，恢复点目标 |
| RTO | Recovery Time Objective，恢复时间目标 |
| RBAC | Role-Based Access Control，基于角色的访问控制 |
| DAG | Directed Acyclic Graph，有向无环图 |
| CI/CD | Continuous Integration / Continuous Deployment |

### 9.2 参考文档

- [FastAPI 官方文档](https://fastapi.tiangolo.com/) — 当前版本 0.128.0
- [LangChain 1.0 官方文档](https://python.langchain.com/docs/)
- [LangGraph 1.0 官方文档](https://langchain-ai.github.io/langgraph/)
- [MCP 协议规范](https://modelcontextprotocol.io/) — 2026 年企业级实现指南
- [MCP Python SDK](https://github.com/modelcontextprotocol/python-sdk)
- [微信公众号开发文档](https://developers.weixin.qq.com/doc/offiaccount/)
- [Elasticsearch 官方文档](https://www.elastic.co/guide/en/elasticsearch/reference/current/index.html)
- [Celery 官方文档](https://docs.celeryq.dev/)
- [Crawl4AI 文档](https://docs.crawl4ai.com/)
- [OpenTelemetry 官方文档](https://opentelemetry.io/docs/)

### 9.3 环境变量清单

```bash
# 数据库
DATABASE_URL=postgresql+asyncpg://wxai:wxai@localhost:5432/wxai
DB_POOL_SIZE=20
DB_MAX_OVERFLOW=10

# Redis
REDIS_URL=redis://localhost:6379/1
CELERY_BROKER_URL=redis://localhost:6379/2
CELERY_RESULT_BACKEND=redis://localhost:6379/3

# Elasticsearch
ELASTICSEARCH_URL=http://localhost:9200
ELASTICSEARCH_INDEX_PREFIX=wxai

# MinIO / S3
MINIO_ENDPOINT=localhost:9000
MINIO_ACCESS_KEY=minioadmin
MINIO_SECRET_KEY=minioadmin
MINIO_BUCKET=wxai-uploads
MINIO_SECURE=false

# LLM API Keys
OPENAI_API_KEY=sk-...
OPENAI_BASE_URL=https://api.openai.com/v1
ANTHROPIC_API_KEY=sk-ant-...
ANTHROPIC_BASE_URL=https://api.anthropic.com

# 本地模型（可选）
LOCAL_LLM_URL=http://localhost:8000/v1
LOCAL_LLM_MODEL=llama3.1-8b

# 微信
WECHAT_APP_ID=wx...
WECHAT_APP_SECRET=...
WECHAT_TOKEN_URL=https://api.weixin.qq.com/cgi-bin/token

# JWT
JWT_SECRET_KEY=your-secret-key-here
JWT_ALGORITHM=HS256
JWT_ACCESS_TOKEN_EXPIRE_MINUTES=15
JWT_REFRESH_TOKEN_EXPIRE_DAYS=7

# 安全
BCRYPT_ROUNDS=12
MAX_LOGIN_ATTEMPTS=5
LOGIN_LOCKOUT_MINUTES=15

# 监控
SENTRY_DSN=https://...
PROMETHEUS_PORT=9090
GRAFANA_PORT=3000

# 日志
LOG_LEVEL=INFO
LOG_FORMAT=json
```

### 9.4 API 设计规范

- **RESTful 设计**: 使用资源名词复数形式，HTTP 方法表示操作
- **版本控制**: URL 路径版本 `/api/v1/...`
- **分页**: 统一使用 cursor-based 分页（默认 page_size=20, max=100）
- **错误响应**: 统一格式
  ```json
  {
    "error": {
      "code": "VALIDATION_ERROR",
      "message": "请求参数校验失败",
      "details": [
        {"field": "email", "message": "无效的邮箱格式"}
      ],
      "trace_id": "abc123"
    }
  }
  ```
- **成功响应**: 统一包装
  ```json
  {
    "data": { ... },
    "meta": {
      "page": 1,
      "page_size": 20,
      "total": 100
    }
  }
  ```

---

**文档审批**

| 角色 | 姓名 | 日期 | 状态 |
|------|------|------|------|
| 产品经理 | | | 待审批 |
| 技术负责人 | | | 待审批 |
| 架构师 | | | 待审批 |
| 安全负责人 | | | 待审批 |

---

> **重要更新说明 (v2.1)**:
> 1. **技术版本更新**: FastAPI 更新至 0.128.0，Celery 更新至 5.6.x，Crawl4AI 更新至 0.8.5+
> 2. **MCP 协议增强**: 新增 Streamable HTTP 传输支持、OAuth 2.1 认证、工具调用日志
> 3. **安全加固**: 新增输入校验、文件上传安全、JWT 刷新令牌轮换
> 4. **可观测性增强**: 新增 OpenTelemetry 分布式追踪、健康检查端点规范
> 5. **数据模型完善**: 新增 PromptTemplate、MCPServer、ConversationMessage 等实体
> 6. **部署架构优化**: 新增 Flower 监控、MinIO 初始化、生产 K8s 建议
> 7. **项目结构标准化**: 基于 uv 包管理、SQLAlchemy 2.0 声明式映射
> 8. **性能指标细化**: 新增 LLM 调用延迟、文件上传速度、搜索响应时间等指标
> 9. **开发计划调整**: 总周期 18 周，新增风险责任人列
> 10. **API 规范补充**: 统一错误/成功响应格式、分页规范、版本控制
