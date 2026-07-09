# WXAI 智能内容平台 - 快速启动指南

## 环境要求

- Python 3.11+
- Docker Desktop（仅用于启动数据库和中间件）

## 快速启动

### 1. 配置环境变量

从 `.env.example` 复制 `.env` 并修改关键配置：

```bash
# Windows
copy .env.example .env

# Linux/Mac
cp .env.example .env
```

修改以下关键配置：

```bash
# 数据库密码（与下方 Docker 启动的密码保持一致）
POSTGRES_PASSWORD=wxai_password
DATABASE_URL=postgresql+asyncpg://wxai:wxai_password@localhost:5432/wxai

# MinIO 密码
MINIO_SECRET_KEY=wxai_minio_password
MINIO_ROOT_PASSWORD=wxai_minio_password

# JWT 密钥（生产环境必须使用强密钥）
SECRET_KEY=your-secret-key-change-this-in-production

# AI 模型配置（按需选一个）
# Ollama 云端 API
OLLAMA_BASE_URL=https://ollama.com
OLLAMA_API_KEY=your_ollama_api_key_here
OLLAMA_MODEL=llama3
```

### 2. 启动数据库和中间件（Docker）

```bash
# 启动基础设施服务（PostgreSQL、Redis、Elasticsearch、MinIO、监控等）
docker compose up -d

# 仅启动核心依赖（更快）
docker compose up -d postgres redis elasticsearch minio

# 查看运行状态
docker compose ps
```

> **说明**：`docker compose up -d` 默认只启动基础设施服务。
> 应用服务（api、celery、frontend、admin、nginx）需要 `docker compose --profile app up -d` 才会启动，
> 通常不需要——后端直接在本机用 Python 跑即可。

### 3. 安装 Python 依赖

```bash
pip install -e ".[dev]"
```

### 4. 初始化数据库

```bash
# Windows
init_db.bat

# Linux/Mac
python -m alembic upgrade head
```

### 5. 启动后端应用

```bash
# Windows
start.bat

# Linux/Mac
python -m uvicorn wxai.main:app --host 0.0.0.0 --port 8000 --reload
```

### 6. 访问应用

- API 服务: http://localhost:8000
- API 文档: http://localhost:8000/docs
- 健康检查: http://localhost:8000/health
- MinIO 控制台: http://localhost:9001
- Grafana: http://localhost:3000 (admin/admin123)
- Jaeger UI: http://localhost:16686

## Docker 服务说明

| 服务 | 默认启动 | 端口 | 说明 |
|------|---------|------|------|
| postgres | ✅ | 5432 | PostgreSQL 数据库 |
| redis | ✅ | 6379 | Redis 缓存 |
| elasticsearch | ✅ | 9200 | Elasticsearch 搜索引擎 |
| minio | ✅ | 9000/9001 | MinIO 对象存储 |
| prometheus | ✅ | 9090 | Prometheus 监控 |
| grafana | ✅ | 3000 | Grafana 可视化 |
| jaeger | ✅ | 16686 | Jaeger 分布式追踪 |
| flower | ✅ | 5555 | Flower Celery 监控 |
| api | ❌ `--profile app` | 8000 | 后端 API（建议本机运行） |
| celery-worker | ❌ `--profile app` | - | Celery Worker |
| celery-beat | ❌ `--profile app` | - | Celery 定时任务 |
| frontend | ❌ `--profile app` | 5173 | 前台前端 |
| admin | ❌ `--profile app` | 5174 | 后台管理 |
| nginx | ❌ `--profile app` | 80/443 | Nginx 反向代理 |

## 常用命令

```bash
# 启动基础设施
docker compose up -d

# 停止基础设施
docker compose down

# 查看日志
docker compose logs -f postgres redis

# 清理数据卷（谨慎！会删除所有数据）
docker compose down -v
```

## 故障排查

### 数据库连接失败

检查 PostgreSQL 是否启动：
```bash
docker compose ps postgres
docker compose logs postgres
```

### Elasticsearch 启动慢

ES 首次启动需要 30-60 秒，查看日志确认状态：
```bash
docker compose logs elasticsearch
```

### AI 服务无响应

检查 `.env` 中的 AI API 配置是否正确。未配置时应用会降级为模拟响应，不影响启动。
