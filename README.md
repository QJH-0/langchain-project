# WXAI 智能内容平台

基于 LangGraph 的多代理新闻聚合系统，集成微信公众号发布、内容管理、用户系统等功能。

## 项目简介

WXAI 智能内容平台是一个现代化的智能内容管理系统，采用多代理架构实现自动化新闻聚合、内容处理和分发。系统支持多种数据源采集，智能去重和内容提取，并提供完整的微信公众号发布功能。

## 核心功能

### 多代理新闻聚合
- 支持 8 种数据源：Reddit、Hacker News、ArXiv、GitHub、RSS、Twitter、Hugging Face、Product Hunt
- 智能去重：标题匹配 + pgvector 语义去重
- 完整 Agent 架构：Collector → Cleaner → Dedup → Extractor → Reviewer → Writer → Translator → Publisher

### 内容管理系统
- 博客管理：创建、编辑、发布博客文章
- 项目管理：展示和管理开源项目
- 页面管理：自定义静态页面
- 内容索引：Elasticsearch 全文搜索

### 用户认证与权限
- JWT 认证机制
- RBAC 权限系统
- 用户管理 API
- 防刷机制

### 微信公众号集成
- Markdown 转 HTML
- 草稿箱管理
- 定时发布
- 多账号支持

### 文件管理
- MinIO 对象存储
- 文件上传 API
- 文件引用管理
- 预签名 URL

## 技术栈

### 后端
- **Web 框架**: FastAPI 0.104+
- **AI 框架**: LangChain 0.1+, LangGraph 0.2+
- **数据库**: PostgreSQL 16 + SQLAlchemy 2.0+
- **缓存**: Redis 7+
- **搜索**: Elasticsearch 8.19+
- **对象存储**: MinIO
- **任务队列**: Celery 5.3+
- **监控**: Prometheus + Grafana + Jaeger

### 前端
- **前台**: Vue 3 + Vite
- **后台管理**: Vue 3 + Element Plus
- **构建工具**: Vite

### 开发工具
- **数据库迁移**: Alembic
- **代码质量**: Ruff + MyPy + Black
- **测试**: Pytest
- **容器化**: Docker + Docker Compose

## 快速开始

### 环境要求

- **操作系统**: Linux (Ubuntu 20.04+, CentOS 7+) 或 Windows 10+
- **Docker**: 20.10.0+
- **Docker Compose**: 2.0.0+
- **Python**: 3.11+ (本地开发)
- **Node.js**: 18+ (本地开发)

### 安装步骤

1. **克隆项目**

```bash
git clone https://github.com/your-org/wxai-platform.git
cd wxai-platform
```

2. **配置环境变量**

```bash
cp .env.example .env
# 编辑 .env 文件，填写必要的配置
```

3. **启动服务**

```bash
# 使用 Docker Compose 启动所有服务
docker-compose up -d

# 查看服务状态
docker-compose ps

# 查看日志
docker-compose logs -f
```

4. **初始化数据库**

```bash
# 运行数据库迁移
docker-compose exec api alembic upgrade head

# 创建初始管理员用户
docker-compose exec api python -c "
from wxai.core.db import get_db
from wxai.models.user import User
from wxai.services.auth import get_password_hash
import asyncio

async def create_admin():
    async for db in get_db():
        admin = User(
            username='admin',
            email='admin@example.com',
            hashed_password=get_password_hash('admin123'),
            is_active=True,
            is_superuser=True
        )
        db.add(admin)
        await db.commit()
        print('Admin user created')
        break

asyncio.run(create_admin())
"
```

5. **访问服务**

- **前台前端**: http://localhost:5173
- **后台管理**: http://localhost:5174
- **API 文档**: http://localhost:8000/docs
- **Grafana**: http://localhost:3000 (admin/admin123)
- **Jaeger**: http://localhost:16686
- **Flower**: http://localhost:5555

## 项目结构

```
wxai-platform/
├── admin/                  # 后台管理前端
│   ├── src/
│   │   ├── api/           # API 接口
│   │   ├── components/    # 组件
│   │   ├── router/        # 路由
│   │   └── stores/        # 状态管理
│   └── package.json
├── frontend/              # 前台前端
│   ├── src/
│   │   ├── api/           # API 接口
│   │   ├── components/    # 组件
│   │   └── router/        # 路由
│   └── package.json
├── src/wxai/             # 后端源码
│   ├── api/              # API 路由
│   ├── core/             # 核心配置
│   ├── db/               # 数据库
│   ├── models/           # 数据模型
│   ├── schemas/          # Pydantic 模式
│   └── services/         # 业务逻辑
├── alembic/              # 数据库迁移
├── docs/                 # 文档
│   ├── DEPLOYMENT.md     # 部署手册
│   └── OPERATIONS.md     # 运维手册
├── monitoring/           # 监控配置
│   ├── grafana/          # Grafana 配置
│   └── prometheus/       # Prometheus 配置
├── nginx/                # Nginx 配置
├── scripts/              # 脚本
├── tests/                # 测试
├── agent_memory/         # 项目记忆
├── docker-compose.yml    # Docker Compose 配置
├── Dockerfile           # Docker 镜像
├── pyproject.toml       # Python 项目配置
└── README.md            # 项目说明
```

## 配置说明

### 环境变量

| 变量名 | 说明 | 默认值 | 必填 |
|--------|------|--------|------|
| ENVIRONMENT | 运行环境 | development | 否 |
| DEBUG | 调试模式 | false | 否 |
| SECRET_KEY | JWT 密钥 | - | 是 |
| DATABASE_URL | 数据库连接 URL | - | 是 |
| REDIS_URL | Redis 连接 URL | redis://localhost:6379/0 | 是 |
| ELASTICSEARCH_URL | Elasticsearch 连接 URL | http://localhost:9200 | 是 |
| MINIO_ENDPOINT | MinIO 端点 | localhost:9000 | 是 |
| MINIO_ACCESS_KEY | MinIO 访问密钥 | minioadmin | 是 |
| MINIO_SECRET_KEY | MinIO 密钥 | minioadmin | 是 |
| OPENAI_API_KEY | OpenAI API 密钥 | - | 否 |
| ANTHROPIC_API_KEY | Anthropic API 密钥 | - | 否 |
| WECHAT_APP_ID | 微信 App ID | - | 否 |
| WECHAT_APP_SECRET | 微信 App Secret | - | 否 |

## 开发指南

### 本地开发

1. **安装依赖**

```bash
# 后端依赖
pip install -e ".[dev]"

# 前端依赖
cd frontend && npm install
cd ../admin && npm install
```

2. **启动基础设施**

```bash
docker-compose up -d postgres redis elasticsearch minio
```

3. **启动后端服务**

```bash
# 设置环境变量
export DATABASE_URL=postgresql+asyncpg://wxai:wxai_password@localhost:5432/wxai
export REDIS_URL=redis://localhost:6379/0
export ELASTICSEARCH_URL=http://localhost:9200

# 运行数据库迁移
alembic upgrade head

# 启动 API 服务
uvicorn wxai.main:app --reload --host 0.0.0.0 --port 8000

# 启动 Celery Worker
celery -A wxai.core.celery_app worker --loglevel=info

# 启动 Celery Beat
celery -A wxai.core.celery_app beat --loglevel=info
```

4. **启动前端服务**

```bash
# 前台前端
cd frontend
npm run dev

# 后台管理
cd admin
npm run dev
```

### 代码规范

```bash
# 代码格式化
black src/wxai

# 代码检查
ruff check src/wxai

# 类型检查
mypy src/wxai

# 运行测试
pytest tests/
```

## 部署指南

详细的部署指南请参考 [DEPLOYMENT.md](docs/DEPLOYMENT.md)

### Docker 部署

```bash
# 构建镜像
docker-compose build

# 启动所有服务
docker-compose up -d

# 检查健康状态
docker-compose ps
curl http://localhost:8000/health
```

### 生产环境配置

1. 修改 `.env` 文件，设置生产环境配置
2. 配置 SSL 证书
3. 配置备份策略
4. 启用监控告警

## 运维指南

详细的运维指南请参考 [OPERATIONS.md](docs/OPERATIONS.md)

### 监控

- **Prometheus**: http://localhost:9090
- **Grafana**: http://localhost:3000
- **Jaeger**: http://localhost:16686
- **Flower**: http://localhost:5555

### 日志

```bash
# 查看所有服务日志
docker-compose logs

# 查看特定服务日志
docker-compose logs -f api
```

### 备份

```bash
# PostgreSQL 备份
docker-compose exec postgres pg_dump -U wxai wxai > backup.sql

# Elasticsearch 快照
curl -X PUT "localhost:9200/_snapshot/wxai_backup_repo/snapshot_$(date +%Y%m%d)?wait_for_completion=true"
```

## 文档

- [部署手册](docs/DEPLOYMENT.md) - 详细的部署指南
- [运维手册](docs/OPERATIONS.md) - 系统运维和故障排查
- [API 文档](http://localhost:8000/docs) - FastAPI 自动生成的 API 文档

## 贡献指南

欢迎贡献代码！请遵循以下步骤：

1. Fork 本仓库
2. 创建特性分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 开启 Pull Request

## 许可证

本项目采用 MIT 许可证 - 详见 LICENSE 文件

## 联系方式

- **项目主页**: https://github.com/your-org/wxai-platform
- **问题反馈**: https://github.com/your-org/wxai-platform/issues
- **邮箱**: support@example.com

## 致谢

感谢所有为本项目做出贡献的开发者！
