# WXAI 智能内容平台 - 部署手册

## 目录

- [环境要求](#环境要求)
- [快速开始](#快速开始)
- [Docker 部署](#docker-部署)
- [Kubernetes 部署](#kubernetes-部署)
- [配置说明](#配置说明)
- [数据库迁移](#数据库迁移)
- [监控配置](#监控配置)
- [故障排查](#故障排查)

## 环境要求

### 硬件要求

- **CPU**: 4 核心及以上
- **内存**: 8GB 及以上
- **磁盘**: 50GB 及以上 SSD
- **网络**: 稳定的互联网连接

### 软件要求

- **操作系统**: Linux (Ubuntu 20.04+, CentOS 7+) 或 Windows 10+
- **Docker**: 20.10.0+
- **Docker Compose**: 2.0.0+
- **Python**: 3.11+ (本地开发)
- **Node.js**: 18+ (本地开发)

## 快速开始

### 1. 克隆项目

```bash
git clone https://github.com/your-org/wxai-platform.git
cd wxai-platform
```

### 2. 配置环境变量

```bash
cp .env.example .env
# 编辑 .env 文件，填写必要的配置
```

### 3. 启动服务

```bash
# 使用 Docker Compose 启动所有服务
docker-compose up -d

# 查看服务状态
docker-compose ps

# 查看日志
docker-compose logs -f
```

### 4. 初始化数据库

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

### 5. 访问服务

- **前台前端**: http://localhost:5173
- **后台管理**: http://localhost:5174
- **API 文档**: http://localhost:8000/docs
- **Grafana**: http://localhost:3000 (admin/admin123)
- **Jaeger**: http://localhost:16686
- **Flower**: http://localhost:5555

## Docker 部署

### 完整部署

```bash
# 构建镜像
docker-compose build

# 启动所有服务
docker-compose up -d

# 检查健康状态
docker-compose ps
curl http://localhost:8000/health
```

### 分步部署

#### 1. 启动基础设施服务

```bash
docker-compose up -d postgres redis elasticsearch minio
```

#### 2. 启动监控服务

```bash
docker-compose up -d prometheus grafana jaeger
```

#### 3. 启动后端服务

```bash
docker-compose up -d api celery-worker celery-beat
```

#### 4. 启动前端服务

```bash
docker-compose up -d frontend admin
```

#### 5. 启动反向代理

```bash
docker-compose up -d nginx
```

### 生产环境配置

#### 1. 修改配置文件

编辑 `.env` 文件，设置生产环境配置：

```env
ENVIRONMENT=production
DEBUG=false
SECRET_KEY=your-production-secret-key

# 数据库配置
DATABASE_URL=postgresql+asyncpg://user:password@postgres:5432/wxai

# Redis 配置
REDIS_URL=redis://redis:6379/0

# Elasticsearch 配置
ELASTICSEARCH_URL=http://elasticsearch:9200

# MinIO 配置
MINIO_ENDPOINT=minio:9000
MINIO_ACCESS_KEY=your-access-key
MINIO_SECRET_KEY=your-secret-key

# AI API 配置
OPENAI_API_KEY=sk-...
ANTHROPIC_API_KEY=sk-ant-...

# 微信配置
WECHAT_APP_ID=your-app-id
WECHAT_APP_SECRET=your-app-secret

# 监控配置
JAEGER_AGENT_HOST=jaeger
SENTRY_DSN=https://...
```

#### 2. 配置 SSL 证书

```bash
# 创建 SSL 证书目录
mkdir -p nginx/ssl

# 复制证书文件
cp your-cert.pem nginx/ssl/cert.pem
cp your-key.pem nginx/ssl/key.pem

# 修改 nginx/nginx.conf，启用 HTTPS 配置
```

#### 3. 配置备份策略

```bash
# 添加定时任务到 crontab
crontab -e

# 每天凌晨 2 点执行 PostgreSQL 备份
0 2 * * * docker-compose exec postgres /usr/local/bin/postgres-backup.sh

# 每天凌晨 3 点执行 Elasticsearch 快照
0 3 * * * docker-compose exec api /app/scripts/es-snapshot.sh
```

## Kubernetes 部署

### 1. 创建命名空间

```bash
kubectl create namespace wxai
```

### 2. 创建 ConfigMap

```bash
kubectl create configmap wxai-config \
  --from-env-file=.env \
  -n wxai
```

### 3. 创建 Secret

```bash
kubectl create secret generic wxai-secrets \
  --from-literal=database-password=your-password \
  --from-literal=redis-password=your-password \
  --from-literal=minio-secret-key=your-secret-key \
  -n wxai
```

### 4. 部署 PostgreSQL

```bash
kubectl apply -f k8s/postgres-statefulset.yaml -n wxai
```

### 5. 部署 Redis

```bash
kubectl apply -f k8s/redis-deployment.yaml -n wxai
```

### 6. 部署 Elasticsearch

```bash
kubectl apply -f k8s/elasticsearch-statefulset.yaml -n wxai
```

### 7. 部署 MinIO

```bash
kubectl apply -f k8s/minio-deployment.yaml -n wxai
```

### 8. 部署应用

```bash
kubectl apply -f k8s/api-deployment.yaml -n wxai
kubectl apply -f k8s/celery-deployment.yaml -n wxai
```

### 9. 部署前端

```bash
kubectl apply -f k8s/frontend-deployment.yaml -n wxai
kubectl apply -f k8s/admin-deployment.yaml -n wxai
```

### 10. 部署 Ingress

```bash
kubectl apply -f k8s/ingress.yaml -n wxai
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
| JAEGER_AGENT_HOST | Jaeger Agent 主机 | - | 否 |
| SENTRY_DSN | Sentry DSN | - | 否 |

### 数据库配置

#### PostgreSQL

- **默认端口**: 5432
- **默认数据库**: wxai
- **默认用户**: wxai
- **连接池大小**: 20

#### Redis

- **默认端口**: 6379
- **数据库**: 0
- **最大连接数**: 50

#### Elasticsearch

- **默认端口**: 9200
- **集群模式**: single-node
- **堆内存**: 1GB

#### MinIO

- **API 端口**: 9000
- **Console 端口**: 9001
- **默认存储桶**: wxai

## 数据库迁移

### 运行迁移

```bash
# 升级到最新版本
docker-compose exec api alembic upgrade head

# 降级到指定版本
docker-compose exec api alembic downgrade -1

# 查看当前版本
docker-compose exec api alembic current

# 查看迁移历史
docker-compose exec api alembic history
```

### 创建新迁移

```bash
# 生成迁移文件
docker-compose exec api alembic revision --autogenerate -m "描述"

# 编辑迁移文件
vim alembic/versions/xxxxx_description.py

# 应用迁移
docker-compose exec api alembic upgrade head
```

## 监控配置

### Prometheus

- **访问地址**: http://localhost:9090
- **配置文件**: monitoring/prometheus/prometheus.yml
- **告警规则**: monitoring/prometheus/rules/alerts.yml

### Grafana

- **访问地址**: http://localhost:3000
- **默认用户**: admin
- **默认密码**: admin123
- **仪表板**: monitoring/grafana/dashboards/

### Jaeger

- **访问地址**: http://localhost:16686
- **服务名**: wxai-api
- **采样率**: 100%

### Flower

- **访问地址**: http://localhost:5555
- **Broker**: Redis
- **监控任务**: Celery 任务队列

## 故障排查

### 常见问题

#### 1. 服务无法启动

```bash
# 检查服务状态
docker-compose ps

# 查看服务日志
docker-compose logs -f [service-name]

# 检查端口占用
netstat -tulpn | grep [port]
```

#### 2. 数据库连接失败

```bash
# 检查 PostgreSQL 状态
docker-compose exec postgres pg_isready

# 检查连接配置
docker-compose exec api python -c "from wxai.core.config import settings; print(settings.DATABASE_URL)"

# 测试连接
docker-compose exec api python -c "
import asyncio
from wxai.core.db import engine

async def test():
    async with engine.connect() as conn:
        print('Database connected successfully')

asyncio.run(test())
"
```

#### 3. Redis 连接失败

```bash
# 检查 Redis 状态
docker-compose exec redis redis-cli ping

# 检查连接配置
docker-compose exec api python -c "from wxai.core.config import settings; print(settings.REDIS_URL)"
```

#### 4. Elasticsearch 健康检查失败

```bash
# 检查 ES 状态
curl http://localhost:9200/_cluster/health

# 检查索引状态
curl http://localhost:9200/_cat/indices?v

# 重建索引
docker-compose exec api python -c "
from wxai.services.search_service import search_service
import asyncio

asyncio.run(search_service.rebuild_index())
"
```

#### 5. Celery 任务不执行

```bash
# 检查 Worker 状态
docker-compose logs -f celery-worker

# 检查 Flower
open http://localhost:5555

# 重启 Worker
docker-compose restart celery-worker
```

### 日志查看

```bash
# 查看所有服务日志
docker-compose logs

# 查看特定服务日志
docker-compose logs -f api

# 查看最近 100 行日志
docker-compose logs --tail=100 api

# 查看特定时间段的日志
docker-compose logs --since=1h api
```

### 性能优化

#### 1. 数据库优化

```sql
-- 创建索引
CREATE INDEX idx_blogs_slug ON blogs(slug);
CREATE INDEX idx_news_articles_source ON news_articles(source_id);
CREATE INDEX idx_news_articles_status ON news_articles(status);

-- 分析查询性能
EXPLAIN ANALYZE SELECT * FROM blogs WHERE status = 'published';
```

#### 2. Redis 优化

```bash
# 设置最大内存
docker-compose exec redis redis-cli CONFIG SET maxmemory 1gb

# 设置淘汰策略
docker-compose exec redis redis-cli CONFIG SET maxmemory-policy allkeys-lru
```

#### 3. Elasticsearch 优化

```bash
# 设置刷新间隔
curl -X PUT "localhost:9200/blogs/_settings" -H 'Content-Type: application/json' -d'
{
  "index": {
    "refresh_interval": "30s"
  }
}
'

# 优化分片数量
curl -X PUT "localhost:9200/blogs/_settings" -H 'Content-Type: application/json' -d'
{
  "index": {
    "number_of_replicas": 0
  }
}
'
```

## 安全加固

### 1. 修改默认密码

```bash
# 修改 PostgreSQL 密码
docker-compose exec postgres psql -U wxai -d wxai -c "ALTER USER wxai WITH PASSWORD 'new-password';"

# 修改 Redis 密钥
# 编辑 docker-compose.yml，添加 requirepass
# 重启 Redis
docker-compose restart redis
```

### 2. 启用 HTTPS

```bash
# 配置 SSL 证书
cp your-cert.pem nginx/ssl/cert.pem
cp your-key.pem nginx/ssl/key.pem

# 修改 nginx 配置，启用 HTTPS
vim nginx/nginx.conf

# 重启 Nginx
docker-compose restart nginx
```

### 3. 配置防火墙

```bash
# 只允许必要端口
ufw allow 80/tcp
ufw allow 443/tcp
ufw allow 22/tcp
ufw enable
```

### 4. 定期更新

```bash
# 更新 Docker 镜像
docker-compose pull

# 重新构建和部署
docker-compose up -d --build
```

## 备份与恢复

### 备份

```bash
# PostgreSQL 备份
docker-compose exec postgres pg_dump -U wxai wxai > backup.sql

# Elasticsearch 快照
curl -X PUT "localhost:9200/_snapshot/wxai_backup_repo/snapshot_$(date +%Y%m%d)?wait_for_completion=true"

# MinIO 备份
mc mirror minio/wxai /backup/minio
```

### 恢复

```bash
# PostgreSQL 恢复
docker-compose exec -T postgres psql -U wxai wxai < backup.sql

# Elasticsearch 恢复
curl -X POST "localhost:9200/_snapshot/wxai_backup_repo/snapshot_20240101/_restore"

# MinIO 恢复
mc mirror /backup/minio minio/wxai
```

## 升级指南

### 1. 备份数据

```bash
# 备份数据库
docker-compose exec postgres pg_dump -U wxai wxai > backup.sql

# 备份配置
cp .env .env.backup
```

### 2. 拉取最新代码

```bash
git pull origin main
```

### 3. 运行数据库迁移

```bash
docker-compose exec api alembic upgrade head
```

### 4. 重新构建镜像

```bash
docker-compose build
```

### 5. 重启服务

```bash
docker-compose up -d
```

### 6. 验证

```bash
# 健康检查
curl http://localhost:8000/health

# 查看日志
docker-compose logs -f
```

## 支持

如有问题，请联系：

- **GitHub Issues**: https://github.com/your-org/wxai-platform/issues
- **Email**: support@example.com
- **文档**: https://docs.example.com
