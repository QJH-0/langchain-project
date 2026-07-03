# WXAI 智能内容平台

基于 LangGraph 的多代理新闻聚合系统，支持微信公众号发布、内容管理、用户系统等功能。

## 技术栈

- **Web框架**: FastAPI 0.104+
- **数据库**: PostgreSQL 16 + SQLAlchemy 2.0 + asyncpg
- **缓存**: Redis 7
- **搜索引擎**: Elasticsearch 8.19
- **对象存储**: MinIO
- **AI框架**: LangGraph + LangChain
- **任务队列**: Celery + Flower
- **配置管理**: Pydantic Settings v2
- **日志**: structlog
- **测试**: pytest + pytest-cov

## 项目结构

```
langchain-project/
├── src/wxai/              # 主应用代码
│   ├── api/              # API 路由
│   ├── core/             # 核心模块（配置、应用）
│   ├── db/               # 数据库会话管理
│   ├── models/           # 数据模型
│   ├── schemas/          # Pydantic Schema
│   ├── services/         # 业务逻辑层
│   └── middleware/       # 中间件
├── tests/                # 测试代码
│   ├── unit/            # 单元测试
│   └── integration/     # 集成测试
├── alembic/              # 数据库迁移
├── docker-compose.yml    # Docker 编排
├── pyproject.toml        # 项目依赖配置
└── agent_memory/         # 项目记忆
```

## 快速开始

### 前置条件

- Docker 和 Docker Compose
- Python 3.11+
- uv (推荐) 或 pip

### 1. 启动基础设施

```bash
# 复制环境变量配置
cp .env.example .env

# 启动 Docker 服务
docker-compose up -d

# 等待服务启动完成
docker-compose ps
```

### 2. 安装依赖

```bash
# 使用 uv (推荐)
uv pip install -e .

# 或使用 pip
pip install -e .
```

### 3. 运行应用

```bash
# 开发模式（热重载）
python -m wxai

# 或使用 uvicorn
uvicorn wxai.core.app:app --reload --host 0.0.0.0 --port 8000
```

### 4. 健康检查

```bash
# 存活检查
curl http://localhost:8000/api/v1/health

# 就绪检查
curl http://localhost:8000/api/v1/ready

# Prometheus 指标
curl http://localhost:8000/api/v1/metrics
```

## 开发指南

### 运行测试

```bash
# 运行所有测试
pytest

# 运行单元测试
pytest tests/unit/

# 运行集成测试
pytest tests/integration/

# 生成覆盖率报告
pytest --cov=src/wxai --cov-report=html
```

### 代码质量检查

```bash
# 代码格式检查
ruff check .
ruff format .

# 类型检查
mypy --strict src/wxai
```

### 数据库迁移

```bash
# 生成迁移文件
alembic revision --autogenerate -m "描述"

# 执行迁移
alembic upgrade head

# 回滚迁移
alembic downgrade -1
```

## API 文档

启动应用后访问：

- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## 开发阶段

当前开发进度：Phase 1 - 基础架构脚手架 ✅

详细开发计划请参考 [开发计划.md](./开发计划.md)

## 许可证

MIT License
