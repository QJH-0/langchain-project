"""数据库种子数据脚本

运行方式:
    python -m scripts.seed_data

该脚本会:
1. 创建所有数据库表
2. 插入假数据（用户、分类、标签、博客、项目、新闻数据源、新闻文章、AI 模型配置、Prompt 模板、MCP Server 配置）
3. 可重复运行（已存在的数据会被跳过）
"""

import asyncio
import sys
import os
from datetime import datetime, timedelta, date

# 确保项目根目录在 Python 路径中
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

import bcrypt

from wxai.db.session import engine, async_session, Base
from wxai.models.user import User
from wxai.models.content import Blog, Category, Tag, blog_tags, Project, Page
from wxai.models.news import NewsSource, NewsArticle
from wxai.models.ai import PromptTemplate, AIModelConfig
from wxai.models.mcp import MCPServerConfig, TransportType, AuthType, ServerStatus



async def create_tables():
    """创建所有数据库表"""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    print("✓ 数据库表已创建/确认存在")


async def seed_users(db):
    """创建用户"""
    users_data = [
        {
            "username": "admin",
            "email": "admin@wxai.com",
            "password": "admin123",
            "full_name": "系统管理员",
            "avatar_url": "https://api.dicebear.com/7.x/avataaars/svg?seed=admin",
            "bio": "全栈开发工程师，热爱开源技术",
            "role": "admin",
            "is_superuser": True,
            "is_active": True,
        },
        {
            "username": "editor",
            "email": "editor@wxai.com",
            "password": "editor123",
            "full_name": "内容编辑",
            "avatar_url": "https://api.dicebear.com/7.x/avataaars/svg?seed=editor",
            "bio": "专注内容创作和编辑",
            "role": "editor",
            "is_superuser": False,
            "is_active": True,
        },
        {
            "username": "viewer",
            "email": "viewer@wxai.com",
            "password": "viewer123",
            "full_name": "普通用户",
            "avatar_url": "https://api.dicebear.com/7.x/avataaars/svg?seed=viewer",
            "bio": "浏览和学习",
            "role": "user",
            "is_superuser": False,
            "is_active": True,
        },
    ]

    for data in users_data:
        from sqlalchemy import select
        existing = await db.execute(select(User).where(User.username == data["username"]))
        if existing.scalar_one_or_none():
            print(f"  用户 {data['username']} 已存在，跳过")
            continue

        user = User(
            username=data["username"],
            email=data["email"],
            hashed_password=bcrypt.hashpw(data["password"].encode('utf-8'), bcrypt.gensalt()).decode('utf-8'),
            full_name=data["full_name"],
            avatar_url=data["avatar_url"],
            bio=data["bio"],
            role=data["role"],
            is_superuser=data["is_superuser"],
            is_active=data["is_active"],
            daily_ai_quota=100 if data["role"] == "admin" else 50,
        )
        db.add(user)
    await db.commit()
    print("✓ 用户数据已创建")


async def seed_categories(db):
    """创建分类"""
    from sqlalchemy import select

    categories_data = [
        {"name": "技术博客", "slug": "tech", "description": "技术学习和实践分享", "sort_order": 1},
        {"name": "AI 与机器学习", "slug": "ai", "description": "人工智能相关文章", "sort_order": 2},
        {"name": "前端开发", "slug": "frontend", "description": "前端技术分享", "sort_order": 3},
        {"name": "后端开发", "slug": "backend", "description": "后端架构与实践", "sort_order": 4},
        {"name": "DevOps", "slug": "devops", "description": "运维与部署", "sort_order": 5},
        {"name": "随笔", "slug": "essay", "description": "个人思考与随笔", "sort_order": 6},
    ]

    for data in categories_data:
        existing = await db.execute(select(Category).where(Category.slug == data["slug"]))
        if existing.scalar_one_or_none():
            continue

        category = Category(**data, is_active=True)
        db.add(category)
    await db.commit()
    print("✓ 分类数据已创建")


async def seed_tags(db):
    """创建标签"""
    from sqlalchemy import select

    tags_data = [
        "Python", "FastAPI", "Vue", "TypeScript", "Docker",
        "PostgreSQL", "Redis", "LangChain", "LangGraph", "MCP",
        "AI", "机器学习", "深度学习", "NLP", "React",
        "Go", "Rust", "Kubernetes", "微服务", "Elasticsearch",
    ]

    for name in tags_data:
        existing = await db.execute(select(Tag).where(Tag.name == name))
        if existing.scalar_one_or_none():
            continue

        slug = name.lower().replace(" ", "-")
        tag = Tag(name=name, slug=slug)
        db.add(tag)
    await db.commit()
    print("✓ 标签数据已创建")


async def seed_blogs(db):
    """创建博客文章"""
    from sqlalchemy import select

    # 获取 admin 用户 ID
    admin_result = await db.execute(select(User).where(User.username == "admin"))
    admin = admin_result.scalar_one_or_none()
    admin_id = admin.id if admin else 1

    # 获取分类
    cat_result = await db.execute(select(Category))
    categories = {c.slug: c for c in cat_result.scalars().all()}

    # 获取标签
    tag_result = await db.execute(select(Tag))
    tags_map = {t.name: t for t in tag_result.scalars().all()}

    blogs_data = [
        {
            "title": "FastAPI 异步编程完全指南",
            "slug": "fastapi-async-guide",
            "summary": "深入探讨 FastAPI 的异步编程模型，包括 async/await、异步数据库操作、并发控制等核心概念。",
            "content": """# FastAPI 异步编程完全指南

## 引言

FastAPI 是一个现代、快速的 Web 框架，基于 Python 的类型提示和异步编程。本文将深入探讨 FastAPI 的异步编程模型。

## async/await 基础

Python 的 `async`/`await` 语法是异步编程的核心：

```python
async def get_user(user_id: int):
    user = await db.fetch_one("SELECT * FROM users WHERE id = $1", user_id)
    return user
```

## 异步数据库操作

使用 SQLAlchemy 2.0 的异步支持：

```python
from sqlalchemy.ext.asyncio import AsyncSession

async def get_items(db: AsyncSession):
    result = await db.execute(select(Item))
    return result.scalars().all()
```

## 并发控制

使用 `asyncio.gather` 实现并发：

```python
async def fetch_all():
    users, posts, comments = await asyncio.gather(
        fetch_users(),
        fetch_posts(),
        fetch_comments()
    )
    return users, posts, comments
```

## 总结

异步编程是提升 Web 应用性能的关键技术，FastAPI 提供了完善的异步支持。
""",
            "category_slug": "backend",
            "tags": ["Python", "FastAPI"],
            "status": "published",
            "cover_url": "https://picsum.photos/seed/fastapi/800/400",
            "view_count": 1280,
        },
        {
            "title": "LangGraph 多代理工作流实战",
            "slug": "langgraph-multi-agent-workflow",
            "summary": "使用 LangGraph 构建多代理 AI 工作流，从状态管理到节点编排的完整实践。",
            "content": """# LangGraph 多代理工作流实战

## 什么是 LangGraph

LangGraph 是 LangChain 团队推出的工作流编排框架，专门用于构建有状态的、多步骤的 AI 应用。

## 核心概念

### State Graph

State Graph 是 LangGraph 的核心，它定义了工作流的状态和节点：

```python
from langgraph.graph import StateGraph

graph = StateGraph(AgentState)
graph.add_node("planner", planner_node)
graph.add_node("executor", executor_node)
graph.add_edge("planner", "executor")
```

### 条件路由

```python
def should_continue(state):
    if state["needs_review"]:
        return "reviewer"
    return "end"

graph.add_conditional_edges("executor", should_continue)
```

## 多代理协作

通过定义不同的代理角色和它们之间的协作流程，可以构建复杂的多代理系统。

## 总结

LangGraph 为构建复杂的 AI 工作流提供了强大的工具。
""",
            "category_slug": "ai",
            "tags": ["LangGraph", "LangChain", "AI"],
            "status": "published",
            "cover_url": "https://picsum.photos/seed/langgraph/800/400",
            "view_count": 856,
        },
        {
            "title": "Vue 3 组合式 API 最佳实践",
            "slug": "vue3-composition-api-best-practices",
            "summary": "Vue 3 组合式 API 的使用技巧和最佳实践，包括响应式系统、自定义 Hook、性能优化等。",
            "content": """# Vue 3 组合式 API 最佳实践

## 响应式系统

### ref vs reactive

```javascript
import { ref, reactive } from 'vue'

const count = ref(0)
const state = reactive({ name: 'Vue', version: 3 })
```

## 自定义 Hook

```javascript
function useCounter(initial = 0) {
  const count = ref(initial)
  const increment = () => count.value++
  const decrement = () => count.value--
  return { count, increment, decrement }
}
```

## 性能优化

- 使用 `shallowRef` 和 `shallowReactive` 减少不必要的深度响应
- 使用 `computed` 缓存计算结果
- 使用 `watchEffect` 自动追踪依赖

## 总结

组合式 API 提供了更灵活的逻辑组织和复用方式。
""",
            "category_slug": "frontend",
            "tags": ["Vue", "TypeScript"],
            "status": "published",
            "cover_url": "https://picsum.photos/seed/vue3/800/400",
            "view_count": 642,
        },
        {
            "title": "Docker Compose 多服务编排详解",
            "slug": "docker-compose-multi-service",
            "summary": "Docker Compose 编排多个服务的最佳实践，包括网络配置、数据持久化、健康检查等。",
            "content": """# Docker Compose 多服务编排详解

## 基本结构

```yaml
version: '3.8'
services:
  web:
    build: .
    ports:
      - "8000:8000"
    depends_on:
      - db
  db:
    image: postgres:16
    environment:
      POSTGRES_PASSWORD: secret
```

## 健康检查

```yaml
services:
  db:
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U postgres"]
      interval: 10s
      timeout: 5s
      retries: 5
```

## 总结

Docker Compose 是开发和部署多服务应用的利器。
""",
            "category_slug": "devops",
            "tags": ["Docker", "Kubernetes"],
            "status": "published",
            "cover_url": "https://picsum.photos/seed/docker/800/400",
            "view_count": 423,
        },
        {
            "title": "MCP 协议与工具集成",
            "slug": "mcp-protocol-integration",
            "summary": "Model Context Protocol (MCP) 协议解析，以及如何集成 MCP Server 和工具。",
            "content": """# MCP 协议与工具集成

## MCP 简介

Model Context Protocol (MCP) 是一个开放协议，允许 AI 模型与外部工具和资源交互。

## JSON 配置导入

MCP Server 可以通过 JSON 配置文件导入：

```json
{
  "mcpServers": {
    "weather": {
      "command": "python",
      "args": ["-m", "weather_server"],
      "env": { "API_KEY": "xxx" }
    }
  }
}
```

## 传输方式

- **StdIO**: 通过标准输入输出通信
- **HTTP**: 通过 HTTP 协议通信
- **SSE**: 通过 Server-Sent Events 通信

## 总结

MCP 为 AI 应用提供了标准化的工具集成方案。
""",
            "category_slug": "ai",
            "tags": ["MCP", "AI", "Python"],
            "status": "published",
            "cover_url": "https://picsum.photos/seed/mcp/800/400",
            "view_count": 356,
        },
        {
            "title": "PostgreSQL 性能优化实战",
            "slug": "postgresql-performance-optimization",
            "summary": "PostgreSQL 数据库性能优化的实战经验，索引策略、查询优化、连接池配置等。",
            "content": """# PostgreSQL 性能优化实战

## 索引优化

### 复合索引

```sql
CREATE INDEX idx_user_status_created ON users (status, created_at DESC);
```

### 部分索引

```sql
CREATE INDEX idx_active_users ON users (email) WHERE is_active = true;
```

## 查询优化

使用 EXPLAIN ANALYZE 分析查询计划：

```sql
EXPLAIN ANALYZE SELECT * FROM blogs WHERE status = 'published' ORDER BY created_at DESC LIMIT 10;
```

## 连接池配置

使用 PgBouncer 管理连接池：

```ini
[pgbouncer]
pool_mode = transaction
max_client_conn = 200
default_pool_size = 20
```

## 总结

数据库优化是一个持续的过程，需要结合实际场景进行调整。
""",
            "category_slug": "backend",
            "tags": ["PostgreSQL"],
            "status": "published",
            "cover_url": "https://picsum.photos/seed/postgres/800/400",
            "view_count": 512,
        },
        {
            "title": "Elasticsearch 全文搜索与向量检索",
            "slug": "elasticsearch-fulltext-vector-search",
            "summary": "使用 Elasticsearch 实现全文搜索和向量检索，以及混合搜索的实践。",
            "content": """# Elasticsearch 全文搜索与向量检索

## 全文搜索

### BM25 评分

```json
{
  "query": {
    "match": {
      "content": "FastAPI 异步编程"
    }
  }
}
```

## 向量搜索

### dense_vector

```json
{
  "query": {
    "knn": {
      "field": "embedding",
      "query_vector": [0.1, 0.2, ...],
      "k": 10
    }
  }
}
```

## 混合搜索

使用 RRF (Reciprocal Rank Fusion) 融合全文搜索和向量搜索结果。

## 总结

混合搜索结合了关键词匹配和语义理解的优势。
""",
            "category_slug": "backend",
            "tags": ["Elasticsearch", "AI"],
            "status": "published",
            "cover_url": "https://picsum.photos/seed/elasticsearch/800/400",
            "view_count": 389,
        },
        {
            "title": "TypeScript 类型体操进阶",
            "slug": "typescript-type-gymnastics",
            "summary": "TypeScript 高级类型技巧，条件类型、映射类型、模板字面量类型等进阶用法。",
            "content": """# TypeScript 类型体操进阶

## 条件类型

```typescript
type IsString<T> = T extends string ? true : false;
```

## 映射类型

```typescript
type Readonly<T> = {
  readonly [P in keyof T]: T[P];
};
```

## 模板字面量类型

```typescript
type EventName = `on${Capitalize<string>}`;
```

## 总结

TypeScript 的类型系统非常强大，掌握高级类型可以让代码更安全。
""",
            "category_slug": "frontend",
            "tags": ["TypeScript"],
            "status": "published",
            "cover_url": "https://picsum.photos/seed/typescript/800/400",
            "view_count": 287,
        },
    ]

    now = datetime.utcnow()
    for i, data in enumerate(blogs_data):
        existing = await db.execute(select(Blog).where(Blog.slug == data["slug"]))
        if existing.scalar_one_or_none():
            continue

        category = categories.get(data["category_slug"])
        blog = Blog(
            title=data["title"],
            slug=data["slug"],
            summary=data["summary"],
            content=data["content"],
            category_id=category.id if category else None,
            cover_url=data["cover_url"],
            status=data["status"],
            visible=True,
            is_deleted=False,
            view_count=data["view_count"],
            reading_time=max(3, len(data["content"]) // 300),
            published_at=now - timedelta(days=i),
            created_by=admin_id,
            created_at=now - timedelta(days=i + 1),
            updated_at=now - timedelta(days=i),
        )
        db.add(blog)
        await db.flush()

        # 添加标签（先 refresh 关系，避免异步懒加载错误）
        await db.refresh(blog, ['tags'])
        blog_tags_list = []
        for tag_name in data["tags"]:
            tag = tags_map.get(tag_name)
            if tag:
                blog_tags_list.append(tag)
        blog.tags = blog_tags_list

    await db.commit()
    print("✓ 博客数据已创建")


async def seed_projects(db):
    """创建项目"""
    from sqlalchemy import select

    projects_data = [
        {
            "title": "WXAI 智能内容平台",
            "slug": "wxai-platform",
            "description": "基于 LangGraph 的多代理新闻聚合和内容管理平台",
            "content": "使用 FastAPI + LangGraph + Vue 3 构建的智能内容平台，支持新闻采集、AI 处理、全文搜索等功能。",
            "tech_stack": ["Python", "FastAPI", "Vue", "LangGraph", "PostgreSQL", "Redis"],
            "github_url": "https://github.com/example/wxai-platform",
            "demo_url": "https://demo.wxai.com",
            "cover_url": "https://picsum.photos/seed/wxai/600/400",
            "featured": True,
            "order_index": 1,
            "stars": 128,
            "start_date": date(2026, 1, 1),
        },
        {
            "title": "MCP Tool Hub",
            "slug": "mcp-tool-hub",
            "description": "MCP 工具集成中心，支持通过 JSON 配置导入 MCP Server",
            "content": "一个统一的 MCP 工具管理平台，支持 StdIO、HTTP、SSE 三种传输方式。",
            "tech_stack": ["Python", "FastAPI", "MCP"],
            "github_url": "https://github.com/example/mcp-tool-hub",
            "demo_url": "",
            "cover_url": "https://picsum.photos/seed/mcp-hub/600/400",
            "featured": True,
            "order_index": 2,
            "stars": 86,
            "start_date": date(2026, 3, 1),
        },
        {
            "title": "Elastic Search Dashboard",
            "slug": "es-dashboard",
            "description": "Elasticsearch 可视化管理和搜索测试工具",
            "content": "基于 Vue 3 和 ECharts 的 Elasticsearch 管理工具。",
            "tech_stack": ["Vue", "TypeScript", "Elasticsearch", "ECharts"],
            "github_url": "https://github.com/example/es-dashboard",
            "demo_url": "https://es-demo.example.com",
            "cover_url": "https://picsum.photos/seed/es-dash/600/400",
            "featured": True,
            "order_index": 3,
            "stars": 45,
            "start_date": date(2026, 2, 15),
        },
        {
            "title": "AI Chat Bot",
            "slug": "ai-chatbot",
            "description": "基于 RAG 的智能对话机器人",
            "content": "使用 LangChain 和向量数据库构建的 RAG 对话系统。",
            "tech_stack": ["Python", "LangChain", "OpenAI", "PostgreSQL"],
            "github_url": "https://github.com/example/ai-chatbot",
            "demo_url": "",
            "cover_url": "https://picsum.photos/seed/chatbot/600/400",
            "featured": False,
            "order_index": 4,
            "stars": 32,
            "start_date": date(2026, 4, 1),
        },
        {
            "title": "DevOps Toolkit",
            "slug": "devops-toolkit",
            "description": "DevOps 自动化工具集",
            "content": "包含 CI/CD、监控、日志收集等 DevOps 工具的集成平台。",
            "tech_stack": ["Go", "Docker", "Kubernetes", "Prometheus"],
            "github_url": "https://github.com/example/devops-toolkit",
            "demo_url": "",
            "cover_url": "https://picsum.photos/seed/devops/600/400",
            "featured": False,
            "order_index": 5,
            "stars": 67,
            "start_date": date(2025, 11, 1),
            "end_date": date(2026, 2, 1),
        },
    ]

    now = datetime.utcnow()
    for i, data in enumerate(projects_data):
        existing = await db.execute(select(Project).where(Project.slug == data["slug"]))
        if existing.scalar_one_or_none():
            continue

        project = Project(
            title=data["title"],
            slug=data["slug"],
            description=data["description"],
            content=data["content"],
            tech_stack=data["tech_stack"],
            github_url=data["github_url"],
            demo_url=data["demo_url"] or None,
            cover_url=data["cover_url"],
            status="published",
            visible=True,
            featured=data["featured"],
            is_deleted=False,
            order_index=data["order_index"],
            stars=data["stars"],
            start_date=data.get("start_date"),
            end_date=data.get("end_date"),
            published_at=now - timedelta(days=i * 7),
            created_at=now - timedelta(days=i * 7 + 1),
            updated_at=now - timedelta(days=i * 7),
        )
        db.add(project)

    await db.commit()
    print("✓ 项目数据已创建")


async def seed_news(db):
    """创建新闻数据源和文章"""
    from sqlalchemy import select

    # 数据源
    sources_data = [
        {
            "name": "Hacker News",
            "source_type": "rss",
            "url": "https://hnrss.org/frontpage",
            "keywords": ["AI", "Python", "startup"],
            "crawl_frequency": "hourly",
            "is_active": True,
        },
        {
            "name": "TechCrunch",
            "source_type": "rss",
            "url": "https://techcrunch.com/feed/",
            "keywords": ["startup", "tech", "AI"],
            "crawl_frequency": "daily",
            "is_active": True,
        },
        {
            "name": "ArXiv AI",
            "source_type": "rss",
            "url": "https://export.arxiv.org/rss/cs.AI",
            "keywords": ["machine learning", "NLP", "computer vision"],
            "crawl_frequency": "daily",
            "is_active": True,
        },
        {
            "name": "GitHub Trending",
            "source_type": "web",
            "url": "https://github.com/trending",
            "keywords": ["open source", "new project"],
            "crawl_frequency": "daily",
            "is_active": False,
        },
    ]

    sources_map = {}
    now = datetime.utcnow()
    for i, data in enumerate(sources_data):
        existing = await db.execute(select(NewsSource).where(NewsSource.name == data["name"]))
        if existing.scalar_one_or_none():
            result = await db.execute(select(NewsSource).where(NewsSource.name == data["name"]))
            sources_map[data["name"]] = result.scalar_one()
            continue

        source = NewsSource(
            **data,
            last_crawled_at=now - timedelta(hours=i + 1),
            last_status="success",
            success_count=10 + i * 5,
            failure_count=i,
        )
        db.add(source)
        await db.flush()
        sources_map[data["name"]] = source

    # 文章
    articles_data = [
        {
            "title": "OpenAI 发布 GPT-5：多模态能力大幅提升",
            "source_name": "TechCrunch",
            "source_url": "https://techcrunch.com/2026/07/01/openai-gpt5",
            "original_content": "OpenAI 今日发布了 GPT-5 模型，在多模态理解、推理能力和代码生成方面有显著提升。新模型支持更长的上下文窗口，并改进了安全性...",
            "status": "processed",
            "ai_summary": "OpenAI 发布 GPT-5 模型，在多模态、推理和代码生成方面有重大提升。",
            "ai_tags": ["AI", "OpenAI", "GPT"],
            "sentiment": "positive",
        },
        {
            "title": "Rust 1.80 发布：新增延迟初始化语法",
            "source_name": "Hacker News",
            "source_url": "https://news.ycombinator.com/item?id=123456",
            "original_content": "Rust 1.80 版本正式发布，新增了延迟初始化语法，改进了编译器错误信息...",
            "status": "processed",
            "ai_summary": "Rust 1.80 发布，新增延迟初始化语法和编译器改进。",
            "ai_tags": ["Rust", "编程语言"],
            "sentiment": "neutral",
        },
        {
            "title": "LangChain 推出 LangGraph Studio 可视化工具",
            "source_name": "ArXiv AI",
            "source_url": "https://arxiv.org/abs/2026.07001",
            "original_content": "LangChain 团队推出了 LangGraph Studio，一个可视化构建和调试 LangGraph 工作流的工具...",
            "status": "pending",
            "ai_summary": None,
            "ai_tags": [],
            "sentiment": None,
        },
        {
            "title": "Vue 3.5 正式发布：响应式系统性能提升 50%",
            "source_name": "Hacker News",
            "source_url": "https://news.ycombinator.com/item?id=123457",
            "original_content": "Vue 3.5 正式发布，响应式系统经过重写后性能提升 50%，新增了 useTemplateRef 等 API...",
            "status": "published",
            "ai_summary": "Vue 3.5 发布，响应式系统性能提升 50%，新增多个 API。",
            "ai_tags": ["Vue", "前端"],
            "sentiment": "positive",
        },
        {
            "title": "深度学习模型压缩新方法：动态剪枝",
            "source_name": "ArXiv AI",
            "source_url": "https://arxiv.org/abs/2026.07002",
            "original_content": "研究者提出了一种新的动态剪枝方法，可以在保持模型精度的同时将模型大小减少 80%...",
            "status": "processing",
            "ai_summary": None,
            "ai_tags": [],
            "sentiment": None,
        },
        {
            "title": "Docker 推出 AI 工具链：简化 ML 模型部署",
            "source_name": "TechCrunch",
            "source_url": "https://techcrunch.com/2026/07/02/docker-ai",
            "original_content": "Docker 发布了新的 AI 工具链，旨在简化机器学习模型的容器化部署流程...",
            "status": "processed",
            "ai_summary": "Docker 推出 AI 工具链简化 ML 部署。",
            "ai_tags": ["Docker", "AI", "DevOps"],
            "sentiment": "neutral",
        },
    ]

    for i, data in enumerate(articles_data):
        existing = await db.execute(
            select(NewsArticle).where(NewsArticle.source_url == data["source_url"])
        )
        if existing.scalar_one_or_none():
            continue

        source = sources_map.get(data["source_name"])
        article = NewsArticle(
            source_id=source.id if source else None,
            title=data["title"],
            original_content=data["original_content"],
            processed_content=data.get("ai_summary"),
            source_url=data["source_url"],
            source_name=data["source_name"],
            author="自动采集",
            published_at=now - timedelta(hours=i * 3),
            status=data["status"],
            keywords=data.get("ai_tags", []),
            ai_summary=data.get("ai_summary"),
            ai_titles=[data["title"]] if data.get("ai_summary") else [],
            ai_tags=data.get("ai_tags", []),
            sentiment=data.get("sentiment"),
            retry_count=0 if data["status"] != "failed" else 1,
            created_at=now - timedelta(hours=i * 3 + 1),
            updated_at=now - timedelta(hours=i * 3),
        )
        db.add(article)

    await db.commit()
    print("✓ 新闻数据已创建")


async def seed_ai_configs(db):
    """创建 AI 模型配置和 Prompt 模板"""
    from sqlalchemy import select

    # AI 模型配置
    models_data = [
        {
            "name": "GPT-4o",
            "provider": "openai",
            "model_name": "gpt-4o",
            "is_default": True,
            "is_active": True,
            "priority": 100,
            "max_tokens": 4096,
            "temperature": 0.7,
        },
        {
            "name": "Claude 3.5 Sonnet",
            "provider": "anthropic",
            "model_name": "claude-3-5-sonnet-20241022",
            "is_default": False,
            "is_active": True,
            "priority": 90,
            "max_tokens": 8192,
            "temperature": 0.7,
        },
        {
            "name": "GPT-4o-mini",
            "provider": "openai",
            "model_name": "gpt-4o-mini",
            "is_default": False,
            "is_active": True,
            "priority": 50,
            "max_tokens": 4096,
            "temperature": 0.5,
        },
    ]

    for data in models_data:
        existing = await db.execute(select(AIModelConfig).where(AIModelConfig.name == data["name"]))
        if existing.scalar_one_or_none():
            continue

        model = AIModelConfig(**data, base_url=None, api_key=None, config=None)
        db.add(model)

    # Prompt 模板
    prompts_data = [
        {
            "name": "news_summary",
            "description": "新闻摘要生成模板",
            "system_prompt": "你是一个专业的新闻编辑，擅长生成简洁准确的摘要。",
            "user_prompt": "请为以下新闻内容生成一段 200 字左右的摘要：\n\n{{ content }}\n\n要求：\n1. 突出核心信息\n2. 语言简洁\n3. 保持客观中立",
            "category": "news",
            "is_active": True,
        },
        {
            "name": "article_rewrite",
            "description": "文章改写模板",
            "system_prompt": "你是一个专业的科技写作编辑，擅长将技术内容改写为通俗易懂的文章。",
            "user_prompt": "请将以下内容改写为 {{ style }} 风格的文章，长度为 {{ length }}：\n\n{{ content }}",
            "category": "content",
            "is_active": True,
        },
        {
            "name": "content_review",
            "description": "内容安全审核模板",
            "system_prompt": "你是一个内容安全审核专家，负责检测内容中的敏感信息。",
            "user_prompt": "请审核以下内容是否存在政治敏感、暴力、广告、版权等问题：\n\n{{ content }}\n\n请返回 JSON 格式的审核结果。",
            "category": "review",
            "is_active": True,
        },
    ]

    for data in prompts_data:
        existing = await db.execute(select(PromptTemplate).where(PromptTemplate.name == data["name"]))
        if existing.scalar_one_or_none():
            continue

        prompt = PromptTemplate(**data, variables_schema=None, few_shot_examples=None)
        db.add(prompt)

    await db.commit()
    print("✓ AI 配置数据已创建")


async def seed_mcp_servers(db):
    """创建 MCP Server 配置"""
    from sqlalchemy import select

    servers_data = [
        {
            "name": "weather-server",
            "description": "天气查询 MCP Server，支持全球城市天气查询",
            "transport_type": TransportType.STDIO,
            "command": "python -m wxai.services.builtin_mcp_servers.weather",
            "env_vars": {"WEATHER_API_KEY": "demo_key"},
            "status": ServerStatus.ACTIVE,
            "is_enabled": True,
            "total_tools": 2,
        },
        {
            "name": "stock-server",
            "description": "股票数据查询 MCP Server",
            "transport_type": TransportType.STDIO,
            "command": "python -m wxai.services.builtin_mcp_servers.stock",
            "env_vars": {},
            "status": ServerStatus.ACTIVE,
            "is_enabled": True,
            "total_tools": 3,
        },
        {
            "name": "remote-search",
            "description": "远程搜索服务 (SSE)",
            "transport_type": TransportType.SSE,
            "command": None,
            "url": "http://localhost:8080/sse",
            "env_vars": {},
            "status": ServerStatus.INACTIVE,
            "is_enabled": False,
            "total_tools": 0,
        },
    ]

    for data in servers_data:
        existing = await db.execute(select(MCPServerConfig).where(MCPServerConfig.name == data["name"]))
        if existing.scalar_one_or_none():
            continue

        server = MCPServerConfig(
            name=data["name"],
            description=data["description"],
            transport_type=data["transport_type"],
            command=data.get("command"),
            url=data.get("url"),
            env_vars=data.get("env_vars"),
            auth_type=AuthType.NONE,
            auth_config=None,
            status=data["status"],
            is_enabled=data["is_enabled"],
            total_tools=data["total_tools"],
            last_health_check=datetime.utcnow() if data["status"] == ServerStatus.ACTIVE else None,
        )
        db.add(server)

    await db.commit()
    print("✓ MCP Server 配置已创建")


async def seed_pages(db):
    """创建静态页面"""
    from sqlalchemy import select

    pages_data = [
        {
            "title": "关于我",
            "slug": "about",
            "content": {
                "sections": [
                    {"type": "intro", "title": "个人简介", "content": "全栈开发工程师，热爱开源技术"},
                    {"type": "skills", "title": "技能标签", "items": ["Python", "Vue", "FastAPI", "Docker"]},
                    {"type": "timeline", "title": "经历", "items": [
                        {"year": "2026", "event": "创建 WXAI 智能内容平台"},
                        {"year": "2024", "event": "深入研究 LangChain 和 AI 应用开发"},
                        {"year": "2022", "event": "开始全栈开发之旅"},
                    ]},
                ]
            },
            "seo_title": "关于 - WXAI",
            "seo_description": "个人简介和技能介绍",
            "is_published": True,
        },
        {
            "title": "首页",
            "slug": "home",
            "content": {
                "sections": [
                    {"type": "hero", "title": "WXAI 智能内容平台", "subtitle": "基于 LangGraph 的多代理新闻聚合系统"},
                    {"type": "features", "items": [
                        {"title": "智能采集", "description": "自动采集多个数据源的新闻"},
                        {"title": "AI 处理", "description": "AI 自动生成摘要和标签"},
                        {"title": "全文搜索", "description": "Elasticsearch 全文和向量搜索"},
                    ]},
                ]
            },
            "is_published": True,
        },
    ]

    for data in pages_data:
        existing = await db.execute(select(Page).where(Page.slug == data["slug"]))
        if existing.scalar_one_or_none():
            continue

        page = Page(**data)
        db.add(page)

    await db.commit()
    print("✓ 页面数据已创建")


async def main():
    """主函数"""
    print("=" * 60)
    print("WXAI 数据库种子数据脚本")
    print("=" * 60)

    # 创建表
    await create_tables()

    # 插入数据
    async with async_session() as db:
        await seed_users(db)
        await seed_categories(db)
        await seed_tags(db)
        await seed_blogs(db)
        await seed_projects(db)
        await seed_news(db)
        await seed_ai_configs(db)
        await seed_mcp_servers(db)
        await seed_pages(db)

    print("=" * 60)
    print("✓ 种子数据创建完成！")
    print()
    print("默认用户:")
    print("  管理员: admin / admin123")
    print("  编辑:   editor / editor123")
    print("  用户:   viewer / viewer123")
    print("=" * 60)

    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
