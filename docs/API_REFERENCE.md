# WXAI 智能内容平台 — API 参考文档

> **版本**: v1.0  
> **更新日期**: 2026-07-09  
> **Base URL**: `/api/v1`  
> **认证方式**: JWT Bearer Token（`Authorization: Bearer <access_token>`）  
> **交互式文档**: `/docs`（Swagger UI） | `/redoc`（ReDoc）

---

## 目录

1. [通用约定](#1-通用约定)
2. [认证 Auth](#2-认证-auth)
3. [博客 Blogs](#3-博客-blogs)
4. [项目 Projects](#4-项目-projects)
5. [分类 Categories](#5-分类-categories)
6. [标签 Tags](#6-标签-tags)
7. [新闻采集 News](#7-新闻采集-news)
8. [AI 处理 AI](#8-ai-处理-ai)
9. [搜索 Search](#9-搜索-search)
10. [AI 对话 Chat](#10-ai-对话-chat)
11. [工作流 Workflows](#11-工作流-workflows)
12. [MCP 管理](#12-mcp-管理)
13. [系统端点 System](#13-系统端点-system)

> **变更说明**: 微信公众号发布功能暂时不实现，当前只做内容爬取和文章生成。

---

## 1. 通用约定

### 响应格式

本平台 API 遵循 RESTful 规范，**直接返回数据对象或数组**，不使用额外包装层。

**单个对象响应**（如博客详情）:
```json
{
  "id": 1,
  "title": "博客标题",
  "slug": "blog-slug",
  ...
}
```

**列表响应**（如博客列表）:
```json
{
  "items": [ { ... }, { ... } ],
  "total": 50,
  "page": 1,
  "page_size": 10
}
```

**错误响应**（FastAPI 标准格式）:
```json
{
  "detail": "错误描述信息"
}
```

**参数校验错误**（422）:
```json
{
  "detail": [
    {
      "loc": ["body", "title"],
      "msg": "field required",
      "type": "value_error.missing"
    }
  ]
}
```

### HTTP 状态码

| 状态码 | 含义 |
|--------|------|
| 200 | 请求成功 |
| 201 | 创建成功 |
| 400 | 请求参数错误 / 业务校验失败 |
| 401 | 未认证或 Token 无效 |
| 403 | 无权限 |
| 404 | 资源不存在 |
| 422 | 参数校验失败（Pydantic 验证） |
| 500 | 服务器内部错误 |

### 认证

需要认证的接口在请求头中携带 JWT Token:

```
Authorization: Bearer <access_token>
```

未携带或 Token 无效时返回 `401 Unauthorized`。

### 分页

所有列表接口统一使用以下查询参数:

| 参数 | 类型 | 默认 | 范围 | 说明 |
|------|------|------|------|------|
| `page` | int | 1 | ≥1 | 页码 |
| `page_size` | int | 10/20 | 1-100 | 每页条数 |

---

## 2. 认证 Auth

### POST `/auth/login`

用户登录，获取 JWT Token。

**请求体**:
```json
{
  "username": "admin",
  "password": "admin123"
}
```

> `username` 字段同时支持用户名和邮箱。

**响应** `200`:
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIs...",
  "refresh_token": "eyJhbGciOiJIUzI1NiIs...",
  "token_type": "bearer"
}
```

**错误**:
- `401` — 用户名或密码错误
- `403` — 用户已被禁用

---

### GET `/auth/me` 🔒

获取当前登录用户信息。

**响应** `200`:
```json
{
  "id": 1,
  "username": "admin",
  "email": "admin@wxai.com",
  "avatar": null,
  "roles": ["admin", "admin"],
  "permissions": ["*"]
}
```

---

### POST `/auth/logout`

用户登出。JWT 为无状态，客户端删除 Token 即可。

**响应** `200`:
```json
{ "message": "已登出" }
```

---

### POST `/auth/refresh`

刷新 Access Token。

**请求体**:
```json
{
  "refresh_token": "eyJhbGciOiJIUzI1NiIs..."
}
```

**响应** `200`: 同 `/auth/login`。

---

## 3. 博客 Blogs

### GET `/blogs`

获取博客列表（公开接口，默认仅返回已发布文章）。

**查询参数**:

| 参数 | 类型 | 默认 | 说明 |
|------|------|------|------|
| `page` | int | 1 | 页码 |
| `page_size` | int | 10 | 每页条数 |
| `category_id` | int | — | 分类 ID 筛选 |
| `tag` | string | — | 标签名称筛选 |
| `status` | string | `published` | 状态筛选 |

**响应** `200`:
```json
{
  "items": [
    {
      "id": 1,
      "title": "FastAPI 异步编程完全指南",
      "slug": "fastapi-async-guide",
      "summary": "深入探讨 FastAPI 的异步编程模型...",
      "category_id": 4,
      "category_name": "后端开发",
      "tags": ["Python", "FastAPI"],
      "cover_url": "https://...",
      "status": "published",
      "view_count": 1280,
      "reading_time": 5,
      "published_at": "2026-07-01T10:00:00",
      "created_at": "2026-07-01T10:00:00",
      "updated_at": "2026-07-01T10:00:00"
    }
  ],
  "total": 8,
  "page": 1,
  "page_size": 10
}
```

---

### GET `/blogs/popular`

获取热门博客（按浏览量降序）。

**查询参数**: `limit` (int, 默认 5, 1-50)

**响应** `200`: `BlogListItem[]`

---

### GET `/blogs/latest`

获取最新博客（按发布时间降序）。

**查询参数**: `limit` (int, 默认 5, 1-50)

**响应** `200`: `BlogListItem[]`

---

### GET `/blogs/{slug}`

获取博客详情（自动增加浏览量）。

**路径参数**: `slug` (string) — URL 标识

**响应** `200`:
```json
{
  "id": 1,
  "title": "FastAPI 异步编程完全指南",
  "slug": "fastapi-async-guide",
  "summary": "...",
  "content": "# FastAPI 异步编程完全指南\n\n...",
  "category_id": 4,
  "category_name": "后端开发",
  "tags": ["Python", "FastAPI"],
  "cover_url": "https://...",
  "status": "published",
  "visible": true,
  "view_count": 1281,
  "reading_time": 5,
  "seo_title": null,
  "seo_description": null,
  "published_at": "2026-07-01T10:00:00",
  "created_by": 1,
  "created_at": "2026-07-01T10:00:00",
  "updated_at": "2026-07-01T10:00:00"
}
```

**错误**: `404` — 博客不存在

---

### GET `/blogs/{blog_id}/related`

获取相关博客（基于标签相似度）。

**路径参数**: `blog_id` (int)

**查询参数**: `limit` (int, 默认 3, 1-20)

**响应** `200`: `BlogListItem[]`

---

### POST `/blogs` 🔒

创建博客。

**请求体**:
```json
{
  "title": "新博客标题",
  "slug": "new-blog-slug",
  "summary": "摘要内容",
  "content": "Markdown 正文",
  "category_id": 1,
  "tags": ["Python", "FastAPI"],
  "cover_url": "https://...",
  "seo_title": "SEO 标题",
  "seo_description": "SEO 描述",
  "seo_keywords": "关键词",
  "status": "draft",
  "visible": true
}
```

**响应** `201`: `BlogResponse`

**错误**: `400` — slug 已存在

---

### PUT `/blogs/{blog_id}` 🔒

更新博客。请求体中所有字段均为可选。

**响应** `200`: `BlogResponse`

---

### DELETE `/blogs/{blog_id}` 🔒

删除博客（软删除）。

**响应** `200`:
```json
{ "message": "已删除" }
```

---

### PATCH `/blogs/{blog_id}/status` 🔒

修改博客状态。

**请求体**:
```json
{ "status": "published" }
```

**响应** `200`: `BlogResponse`

---

## 4. 项目 Projects

### GET `/projects`

获取项目列表（公开接口，仅返回已发布项目）。

**查询参数**:

| 参数 | 类型 | 默认 | 说明 |
|------|------|------|------|
| `page` | int | 1 | 页码 |
| `page_size` | int | 10 | 每页条数 |
| `tech_stack` | string | — | 技术栈筛选 |
| `is_featured` | bool | — | 精选筛选 |

**响应** `200`:
```json
{
  "items": [
    {
      "id": 1,
      "title": "WXAI 智能内容平台",
      "slug": "wxai-platform",
      "description": "基于 LangGraph 的多代理新闻聚合系统",
      "content": "...",
      "tech_stack": ["Python", "FastAPI", "Vue", "LangGraph"],
      "github_url": "https://github.com/example/wxai-platform",
      "demo_url": "https://demo.wxai.com",
      "cover_url": "https://...",
      "status": "published",
      "visible": true,
      "featured": true,
      "order_index": 1,
      "stars": 128,
      "start_date": "2026-01-01",
      "end_date": null,
      "published_at": "2026-07-01T10:00:00",
      "created_at": "2026-06-30T10:00:00",
      "updated_at": "2026-07-01T10:00:00"
    }
  ],
  "total": 5,
  "page": 1,
  "page_size": 10
}
```

---

### GET `/projects/featured`

获取精选项目。

**查询参数**: `limit` (int, 默认 6, 1-50)

**响应** `200`: `ProjectResponse[]`

---

### GET `/projects/{slug}`

获取项目详情。

**响应** `200`: `ProjectResponse`

**错误**: `404` — 项目不存在

---

### POST `/projects` 🔒

创建项目。

**请求体**:
```json
{
  "title": "新项目",
  "slug": "new-project",
  "description": "项目描述",
  "content": "Markdown 详情",
  "tech_stack": ["Python", "FastAPI"],
  "github_url": "https://github.com/...",
  "demo_url": "https://demo...",
  "cover_url": "https://...",
  "status": "draft",
  "visible": true,
  "featured": false,
  "order_index": 0,
  "stars": 0,
  "start_date": "2026-01-01",
  "end_date": null
}
```

**响应** `201`: `ProjectResponse`

---

### PUT `/projects/{project_id}` 🔒

更新项目。所有字段可选。

**响应** `200`: `ProjectResponse`

---

### DELETE `/projects/{project_id}` 🔒

删除项目（软删除）。

**响应** `200`:
```json
{ "message": "已删除" }
```

---

## 5. 分类 Categories

### GET `/categories`

获取分类列表（公开接口）。

**查询参数**: `active_only` (bool, 默认 false)

**响应** `200`:
```json
{
  "items": [
    {
      "id": 1,
      "name": "技术博客",
      "slug": "tech",
      "description": "技术学习和实践分享",
      "sort_order": 1,
      "is_active": true,
      "created_at": "2026-07-01T10:00:00",
      "updated_at": "2026-07-01T10:00:00"
    }
  ],
  "total": 6
}
```

---

### GET `/categories/{id_or_slug}`

获取分类详情（支持 ID 或 slug）。

**响应** `200`: `CategoryResponse`

**错误**: `404` — 分类不存在

---

### POST `/categories` 🔒

创建分类。

**请求体**:
```json
{
  "name": "新分类",
  "slug": "new-category",
  "description": "分类描述",
  "sort_order": 1,
  "is_active": true
}
```

**响应** `201`: `CategoryResponse`

---

### PUT `/categories/{category_id}` 🔒

更新分类。所有字段可选。

**响应** `200`: `CategoryResponse`

---

### DELETE `/categories/{category_id}` 🔒

删除分类。如果分类下有博客则无法删除。

**响应** `200`:
```json
{ "message": "已删除" }
```

**错误**: `400` — 该分类下还有博客，无法删除

---

## 6. 标签 Tags

### GET `/tags`

获取标签列表（公开接口）。

**查询参数**:

| 参数 | 类型 | 默认 | 说明 |
|------|------|------|------|
| `sort` | string | `name` | 排序方式: `name` / `count` |
| `page` | int | 1 | 页码 |
| `page_size` | int | 50 | 每页条数 |

**响应** `200`:
```json
{
  "items": [
    {
      "id": 1,
      "name": "Python",
      "slug": "python",
      "created_at": "2026-07-01T10:00:00"
    }
  ],
  "total": 20
}
```

---

### GET `/tags/popular`

获取热门标签（按使用次数排序）。

**查询参数**: `limit` (int, 默认 20, 1-100)

**响应** `200`: `TagResponse[]`

---

### POST `/tags` 🔒

创建标签。

**请求体**:
```json
{
  "name": "新标签",
  "slug": "new-tag"
}
```

**响应** `201`: `TagResponse`

---

### DELETE `/tags/{tag_id}` 🔒

删除标签。

**响应** `200`:
```json
{ "message": "已删除" }
```

---

## 7. 新闻采集 News

> 微信公众号发布功能暂时不实现，当前只做内容爬取和文章生成。

### GET `/news/sources` 🔒

获取新闻数据源列表。

**查询参数**:

| 参数 | 类型 | 默认 | 说明 |
|------|------|------|------|
| `active_only` | bool | false | 是否只返回启用的 |
| `page` | int | 1 | 页码 |
| `page_size` | int | 20 | 每页条数 |

**响应** `200`:
```json
{
  "items": [
    {
      "id": 1,
      "name": "Hacker News",
      "source_type": "rss",
      "url": "https://hnrss.org/frontpage",
      "config": null,
      "keywords": ["AI", "Python", "startup"],
      "crawl_frequency": "hourly",
      "cron_expression": null,
      "is_active": true,
      "last_crawled_at": "2026-07-09T08:00:00",
      "last_status": "success",
      "last_error": null,
      "success_count": 15,
      "failure_count": 0,
      "created_at": "2026-07-01T10:00:00",
      "updated_at": "2026-07-09T08:00:00"
    }
  ],
  "total": 4
}
```

---

### POST `/news/sources` 🔒

创建新闻数据源。

**请求体**:
```json
{
  "name": "New RSS Source",
  "source_type": "rss",
  "url": "https://example.com/feed/",
  "config": { "selector": "..." },
  "keywords": ["AI", "tech"],
  "crawl_frequency": "hourly",
  "cron_expression": null,
  "is_active": true
}
```

**响应** `201`: `NewsSourceResponse`

---

### PUT `/news/sources/{source_id}` 🔒

更新数据源。所有字段可选。

**响应** `200`: `NewsSourceResponse`

---

### DELETE `/news/sources/{source_id}` 🔒

删除数据源。

**响应** `200`:
```json
{ "message": "已删除" }
```

---

### POST `/news/sources/{source_id}/crawl` 🔒

手动触发采集。

**响应** `200`:
```json
{
  "message": "采集任务已触发: Hacker News",
  "source_id": 1,
  "status": "triggered"
}
```

---

### GET `/news/articles` 🔒

获取新闻文章列表。

**查询参数**:

| 参数 | 类型 | 默认 | 说明 |
|------|------|------|------|
| `source_id` | int | — | 数据源 ID 筛选 |
| `status` | string | — | 状态筛选: `pending`/`processing`/`processed`/`published`/`failed` |
| `page` | int | 1 | 页码 |
| `page_size` | int | 20 | 每页条数 |

**响应** `200`:
```json
{
  "items": [
    {
      "id": 1,
      "source_id": 2,
      "title": "OpenAI 发布 GPT-5",
      "original_content": "...",
      "processed_content": "...",
      "source_url": "https://techcrunch.com/...",
      "source_name": "TechCrunch",
      "author": "自动采集",
      "published_at": "2026-07-09T06:00:00",
      "status": "processed",
      "keywords": ["AI", "OpenAI", "GPT"],
      "ai_summary": "OpenAI 发布 GPT-5 模型...",
      "ai_titles": ["OpenAI 发布 GPT-5"],
      "ai_content": null,
      "ai_tags": ["AI", "OpenAI", "GPT"],
      "sentiment": "positive",
      "wechat_draft_id": null,
      "retry_count": 0,
      "created_at": "2026-07-09T05:00:00",
      "updated_at": "2026-07-09T06:00:00"
    }
  ],
  "total": 6,
  "page": 1,
  "page_size": 20
}
```

---

### GET `/news/articles/{article_id}` 🔒

获取新闻文章详情。

**响应** `200`: `NewsArticleResponse`

---

### POST `/news/articles/{article_id}/process` 🔒

触发 AI 处理。将文章从 `pending`/`failed` 状态变为 `processing`，处理完成后变为 `processed`。

**响应** `200`:
```json
{
  "message": "AI 处理完成",
  "article_id": 3,
  "status": "processed",
  "ai_summary": "本文讨论了...",
  "ai_tags": ["AI", "技术", "新闻"]
}
```

**错误**:
- `400` — 文章当前状态不允许处理
- `500` — AI 处理失败

---

### POST `/news/articles/{article_id}/publish` 🔒

发布文章（将已 AI 处理的文章标记为已发布）。

**响应** `200`:
```json
{
  "message": "文章已发布为博客",
  "article_id": 1,
  "status": "published"
}
```

**错误**: `400` — 文章尚未完成 AI 处理

---

## 8. AI 处理 AI

### GET `/ai/models` 🔒

获取 AI 模型配置列表。

**查询参数**: `active_only` (bool, 默认 false)

**响应** `200`:
```json
[
  {
    "id": 1,
    "name": "GPT-4o",
    "provider": "openai",
    "model_name": "gpt-4o",
    "base_url": null,
    "is_default": true,
    "is_active": true,
    "priority": 100,
    "max_tokens": 4096,
    "temperature": 0.7,
    "config": null,
    "created_at": "2026-07-01T10:00:00",
    "updated_at": "2026-07-01T10:00:00"
  }
]
```

---

### POST `/ai/models` 🔒

创建 AI 模型配置。

**请求体**:
```json
{
  "name": "GPT-4o",
  "provider": "openai",
  "model_name": "gpt-4o",
  "api_key": "sk-...",
  "base_url": null,
  "is_default": true,
  "is_active": true,
  "priority": 100,
  "max_tokens": 4096,
  "temperature": 0.7,
  "config": null
}
```

**响应** `201`: `AIModelConfigResponse`

---

### PUT `/ai/models/{model_id}` 🔒

更新模型配置。所有字段可选。

**响应** `200`: `AIModelConfigResponse`

---

### DELETE `/ai/models/{model_id}` 🔒

删除模型配置。

**响应** `200`:
```json
{ "message": "已删除" }
```

---

### GET `/ai/prompts` 🔒

获取 Prompt 模板列表。

**查询参数**:

| 参数 | 类型 | 默认 | 说明 |
|------|------|------|------|
| `category` | string | — | 分类筛选 |
| `active_only` | bool | false | 是否只返回启用的 |

**响应** `200`: `PromptTemplateResponse[]`

---

### POST `/ai/prompts` 🔒

创建 Prompt 模板。

**请求体**:
```json
{
  "name": "news_summary",
  "description": "新闻摘要生成模板",
  "system_prompt": "你是一个专业的新闻编辑...",
  "user_prompt": "请为以下内容生成摘要：\n\n{{ content }}",
  "few_shot_examples": null,
  "variables_schema": null,
  "is_active": true,
  "category": "news"
}
```

**响应** `201`: `PromptTemplateResponse`

---

### PUT `/ai/prompts/{prompt_id}` 🔒

更新 Prompt 模板（版本号自动递增）。

**响应** `200`: `PromptTemplateResponse`

---

### POST `/ai/prompts/{prompt_id}/render` 🔒

渲染 Prompt 模板（测试用）。使用 Jinja2 模板引擎。

**请求体**:
```json
{
  "variables": {
    "content": "这是一段测试内容",
    "style": "blog"
  }
}
```

**响应** `200`:
```json
{
  "system_prompt": "你是一个专业的新闻编辑...",
  "user_prompt": "请为以下内容生成摘要：\n\n这是一段测试内容"
}
```

---

### POST `/ai/generate` 🔒

AI 内容生成。根据原始内容生成摘要、关键词、标题候选等。

**请求体**:
```json
{
  "content": "原始 Markdown 内容",
  "style": "blog",
  "length": "medium",
  "model": null,
  "prompt_template_name": null
}
```

**响应** `200`:
```json
{
  "summary": "本文主要讨论了...的相关内容，提供了深入的分析和实践建议。",
  "key_points": [
    "核心技术概念与原理解析",
    "实际应用场景与案例分析",
    "最佳实践与注意事项",
    "未来发展趋势与展望"
  ],
  "titles": [
    "深度解析：...",
    "... 完全指南",
    "从零开始理解 ..."
  ],
  "content": "完整正文内容",
  "tags": ["AI", "技术", "blog"],
  "sentiment": "neutral",
  "suggested_cover_prompt": "A modern illustration about ..."
}
```

---

### POST `/ai/review` 🔒

内容安全审核。

**请求体**:
```json
{
  "content": "待审核内容",
  "check_dimensions": ["political", "violence", "ad", "copyright"]
}
```

**响应** `200`:
```json
{
  "passed": true,
  "result": "pass",
  "confidence": 0.95,
  "details": [
    {
      "dimension": "political",
      "result": "pass",
      "confidence": 0.95,
      "message": "未检测到 political 相关风险"
    }
  ]
}
```

---

## 9. 搜索 Search

### GET `/search`

全文搜索（GET 方式，兼容前端直接调用）。

**查询参数**:

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `query` | string | 是 | 搜索关键词 (1-500 字) |
| `type` | string | 否 | 内容类型: `blog`/`project`/`news`/`all`（默认 all） |
| `page` | int | 否 | 页码（默认 1） |
| `page_size` | int | 否 | 每页条数（默认 10） |

**响应** `200`:
```json
{
  "total": 15,
  "page": 1,
  "page_size": 10,
  "results": [
    {
      "id": "1",
      "content_type": "blog",
      "title": "标题",
      "content": "内容片段...",
      "url": "/blogs/fastapi-guide",
      "author": null,
      "category": null,
      "tags": null,
      "created_at": "2026-07-01T10:00:00",
      "score": 12.5,
      "highlight": "<em>FastAPI</em> 是一个..."
    }
  ],
  "search_time_ms": 45.2,
  "query": "FastAPI",
  "used_vector": false,
  "hybrid_weight": 0.5
}
```

> **注意**: 搜索功能需要 Elasticsearch 服务可用。

---

### POST `/search/query`

全文搜索（POST 方式，支持更复杂参数）。

**请求体**:
```json
{
  "query": "FastAPI",
  "content_types": ["blog", "news"],
  "page": 1,
  "page_size": 10,
  "use_vector": false,
  "hybrid_weight": 0.5,
  "sort_by": "date",
  "date_from": null,
  "date_to": null
}
```

**响应** `200`: 同 GET `/search`

---

### GET `/search/suggestions`

搜索建议（自动补全）。

**查询参数**: `query` 或 `prefix` (string, 必填), `limit` (int, 默认 10)

**响应** `200`:
```json
{
  "suggestions": [
    { "keyword": "FastAPI", "search_count": 0 }
  ]
}
```

---

### POST `/search/index/rebuild`

重建搜索索引。

**请求体**:
```json
{
  "content_type": "blog",
  "content_ids": [1, 2, 3]
}
```

**响应** `200`:
```json
{
  "message": "索引重建任务已启动: blogs",
  "content_ids": [1, 2, 3]
}
```

---

### GET `/search/index/stats`

获取索引统计信息。

**响应** `200`:
```json
{
  "blogs": {
    "index_name": "blogs",
    "content_type": "blog",
    "total_count": 8,
    "indexed_count": 8,
    "vectorized_count": 8,
    "error_count": 0
  },
  "projects": { ... },
  "news": { ... }
}
```

---

## 10. AI 对话 Chat

> 对话 API 挂载在 `/search` 前缀下。

### POST `/search/chat/stream`

AI 流式对话（SSE）。

**请求体**:
```json
{
  "session_id": "optional-session-id",
  "message": "用户消息内容",
  "model": "gpt-4o",
  "use_rag": true
}
```

**响应**: `text/event-stream`
```
data: {"type": "chunk", "content": "你", "role": "assistant"}
data: {"type": "chunk", "content": "好", "role": "assistant"}
data: {"type": "done", "content": "你好！", "role": "assistant"}
```

---

### POST `/search/sessions`

创建对话会话。

**请求体**:
```json
{
  "title": "新对话"
}
```

**响应** `200`: `ChatSessionResponse`

---

### GET `/search/sessions`

获取会话列表。

**查询参数**: `page` (int, 默认 1), `page_size` (int, 默认 20)

**响应** `200`:
```json
{
  "total": 5,
  "page": 1,
  "page_size": 20,
  "sessions": [
    {
      "id": 1,
      "session_id": "abc-123",
      "user_id": 1,
      "title": "关于 FastAPI 的对话",
      "total_messages": 4,
      "total_tokens": 1024,
      "is_active": true,
      "created_at": "2026-07-01T10:00:00",
      "updated_at": "2026-07-01T11:00:00",
      "last_message_at": "2026-07-01T11:00:00"
    }
  ]
}
```

---

### GET `/search/sessions/{session_id}`

获取会话详情。

**响应** `200`: `ChatSessionResponse`

---

### PUT `/search/sessions/{session_id}`

更新会话（如重命名）。

**请求体**:
```json
{ "title": "新标题" }
```

**响应** `200`: `ChatSessionResponse`

---

### DELETE `/search/sessions/{session_id}`

删除会话（软删除）。

**响应** `200`:
```json
{ "message": "会话已删除" }
```

---

### GET `/search/sessions/{session_id}/history`

获取会话消息历史。

**响应** `200`:
```json
{
  "session_id": 1,
  "messages": [
    {
      "id": 1,
      "session_id": "abc-123",
      "role": "user",
      "content": "你好",
      "search_results": null,
      "sources": null,
      "prompt_tokens": 10,
      "completion_tokens": 20,
      "total_tokens": 30,
      "model": "gpt-4o",
      "created_at": "2026-07-01T10:00:00"
    }
  ]
}
```

---

## 11. 工作流 Workflows

> 工作流 API 需要认证。

### POST `/workflows`

创建工作流。

### GET `/workflows`

获取工作流列表。

**查询参数**: `page`, `page_size`, `workflow_type`, `is_active`

### GET `/workflows/{workflow_id}`

获取工作流详情。

### PUT `/workflows/{workflow_id}`

更新工作流。

### DELETE `/workflows/{workflow_id}`

删除工作流。

### POST `/workflows/{workflow_id}/trigger`

触发工作流执行。

**请求体**:
```json
{
  "input_data": { "article_id": 1 },
  "config_overrides": {}
}
```

### POST `/workflows/{workflow_id}/control`

控制工作流执行（暂停/恢复/终止）。

**请求体**:
```json
{
  "execution_id": 1,
  "action": "pause"
}
```

### GET `/workflows/{workflow_id}/executions`

获取工作流执行历史。

### GET `/workflows/executions/{execution_id}`

获取执行详情（含节点执行记录）。

### GET `/workflows/executions/{execution_id}/visualization`

获取工作流 DAG 可视化（Mermaid 格式）。

### GET `/workflows/templates`

获取工作流模板列表。

### POST `/workflows/templates`

从模板创建工作流。

---

## 12. MCP 管理

> MCP API 支持通过 JSON 配置文件批量导入 MCP Server，兼容 Claude Desktop / Cursor 的 `mcpServers` 格式。

### Server 管理

#### GET `/mcp/servers`

获取 MCP Server 列表。

**查询参数**: `enabled_only` (bool), `active_only` (bool)

**响应** `200`:
```json
{
  "servers": [
    {
      "id": 1,
      "name": "weather-server",
      "description": "天气查询 MCP Server",
      "transport_type": "stdio",
      "command": "python -m weather_mcp_server",
      "url": null,
      "env_vars": { "API_KEY": "..." },
      "status": "active",
      "is_enabled": true,
      "total_tools": 2,
      "last_health_check": "2026-07-09T08:00:00",
      "last_error": null,
      "created_at": "2026-07-01T10:00:00",
      "updated_at": "2026-07-09T08:00:00"
    }
  ],
  "total": 3
}
```

#### POST `/mcp/servers`

创建 MCP Server 配置。

**请求体**:
```json
{
  "name": "weather-server",
  "description": "天气查询 MCP Server",
  "transport_type": "stdio",
  "command": "python -m weather_mcp_server",
  "url": null,
  "env_vars": { "API_KEY": "..." },
  "auth_type": "none",
  "auth_config": null
}
```

**响应** `200`: `MCPServerConfigResponse`

#### GET `/mcp/servers/{server_id}`

获取 Server 详情。

#### PUT `/mcp/servers/{server_id}`

更新 Server 配置。

#### DELETE `/mcp/servers/{server_id}`

删除 Server。

#### POST `/mcp/servers/{server_id}/enable`

启用 Server。

#### POST `/mcp/servers/{server_id}/disable`

禁用 Server。

#### POST `/mcp/servers/{server_id}/connect`

连接 Server。

#### POST `/mcp/servers/{server_id}/disconnect`

断开 Server 连接。

#### POST `/mcp/servers/{server_id}/reconnect`

重新连接 Server。

#### GET `/mcp/servers/{server_id}/status`

获取 Server 状态。

**响应** `200`:
```json
{
  "id": 1,
  "name": "weather-server",
  "status": "active",
  "is_enabled": true,
  "total_tools": 2,
  "active_tools": 2,
  "total_calls": 50,
  "total_success": 48,
  "total_errors": 2,
  "last_health_check": "2026-07-09T08:00:00",
  "last_error": null,
  "updated_at": "2026-07-09T08:00:00"
}
```

### 工具管理

#### GET `/mcp/servers/{server_id}/tools`

列出 Server 的工具。

**查询参数**: `active_only` (bool, 默认 true)

#### GET `/mcp/servers/{server_id}/tools/{tool_name}`

获取特定工具详情。

#### POST `/mcp/servers/{server_id}/tools/discover`

发现并注册 Server 工具。

#### POST `/mcp/tools/call`

调用 MCP 工具。

**请求体**:
```json
{
  "server_id": 1,
  "tool_name": "get_weather",
  "arguments": { "city": "Beijing" },
  "timeout": 30
}
```

**响应** `200`:
```json
{
  "success": true,
  "result": { "temperature": 25, "condition": "sunny" },
  "error": null,
  "trace_id": "abc-123",
  "latency_ms": 120
}
```

### 调用日志

#### GET `/mcp/logs`

获取调用日志列表。

**查询参数**: `server_id`, `tool_name`, `status`, `limit` (默认 50), `offset` (默认 0)

#### GET `/mcp/logs/{log_id}`

获取调用日志详情。

### JSON 配置导入/导出

#### POST `/mcp/import`

从 JSON 配置批量导入 MCP Server（兼容 Claude Desktop / Cursor 格式）。

**请求体**:
```json
{
  "mcpServers": {
    "weather": {
      "command": "python",
      "args": ["-m", "weather_server"],
      "env": { "API_KEY": "xxx" }
    },
    "remote-search": {
      "url": "http://localhost:8080/sse",
      "transport": "sse",
      "headers": { "Authorization": "Bearer token123" }
    }
  }
}
```

**响应** `200`:
```json
{
  "total": 2,
  "success": 2,
  "failed": 0,
  "results": [
    {
      "name": "weather",
      "success": true,
      "message": "导入成功",
      "server_id": 4
    },
    {
      "name": "remote-search",
      "success": true,
      "message": "导入成功",
      "server_id": 5
    }
  ]
}
```

#### POST `/mcp/import/file`

从 JSON 文件批量导入 MCP Server。

**请求**: `multipart/form-data`

| 字段 | 类型 | 说明 |
|------|------|------|
| `file` | File | JSON 配置文件 |

文件格式同 `/mcp/import` 请求体。

**响应** `200`: 同 `/mcp/import`

#### GET `/mcp/export`

导出当前 MCP Server 配置为 JSON（兼容 Claude Desktop 格式）。

**响应** `200`:
```json
{
  "mcpServers": {
    "weather-server": {
      "command": "python",
      "args": ["-m", "weather_mcp_server"],
      "env": { "API_KEY": "..." }
    },
    "remote-search": {
      "url": "http://localhost:8080/sse",
      "transport": "sse"
    }
  }
}
```

---

## 13. 系统端点 System

### GET `/health`

健康检查（存活探针）。

**响应** `200`:
```json
{
  "status": "ok",
  "workflow_engine": "initialized"
}
```

---

### GET `/metrics`

Prometheus 指标端点。

**响应**: `text/plain`（Prometheus 格式）

---

### GET `/docs`

Swagger UI 交互式 API 文档。

### GET `/redoc`

ReDoc API 文档。

---

## 附录

### 认证标记

| 标记 | 说明 |
|------|------|
| 无标记 | 公开接口，无需认证 |
| 🔒 | 需要认证（Bearer Token） |

### 默认用户（种子数据）

| 用户名 | 密码 | 角色 |
|--------|------|------|
| `admin` | `admin123` | 管理员 |
| `editor` | `editor123` | 编辑 |
| `viewer` | `viewer123` | 普通用户 |

运行 `python -m scripts.seed_data` 创建种子数据。
