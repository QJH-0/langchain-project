# WXAI 智能内容平台 - 运维手册

## 目录

- [系统架构](#系统架构)
- [日常运维](#日常运维)
- [监控告警](#监控告警)
- [日志管理](#日志管理)
- [备份恢复](#备份恢复)
- [性能优化](#性能优化)
- [故障处理](#故障处理)
- [安全运维](#安全运维)
- [容量规划](#容量规划)

## 系统架构

### 组件架构

```
┌─────────────────────────────────────────────────────────────┐
│                        Nginx 反向代理                        │
└─────────────────────────────────────────────────────────────┘
                              │
              ┌───────────────┼───────────────┐
              │               │               │
┌─────────────▼──────┐ ┌──────▼──────┐ ┌─────▼──────┐
│   前台前端 (Vue)    │ │ 后台管理     │ │  后端 API   │
│   Port: 5173       │ │ Port: 5174  │ │ Port: 8000  │
└────────────────────┘ └─────────────┘ └────────────┘
                                              │
              ┌───────────────┬───────────────┼───────────────┐
              │               │               │               │
┌─────────────▼──────┐ ┌────▼──────┐ ┌────▼──────┐ ┌─────▼──────┐
│   PostgreSQL       │ │   Redis   │ │Elasticsearch│ │   MinIO    │
│   Port: 5432       │ │Port: 6379 │ │Port: 9200   │ │Port: 9000  │
└────────────────────┘ └───────────┘ └────────────┘ └────────────┘
              │               │               │               │
┌─────────────▼──────┐ ┌────▼──────┐ ┌────▼──────┐ ┌─────▼──────┐
│   Celery Worker    │ │Celery Beat │ │Prometheus  │ │   Grafana  │
│   任务队列处理      │ │定时任务调度 │ │Port: 9090  │ │Port: 3000  │
└────────────────────┘ └───────────┘ └────────────┘ └────────────┘
              │
┌─────────────▼──────┐
│   Jaeger           │
│   分布式追踪       │
│   Port: 16686      │
└────────────────────┘
```

### 数据流

1. **用户请求**: 用户 → Nginx → 前端/后端
2. **API 调用**: 前端 → Nginx → 后端 API
3. **数据库操作**: 后端 → PostgreSQL
4. **缓存操作**: 后端 → Redis
5. **搜索操作**: 后端 → Elasticsearch
6. **文件存储**: 后端 → MinIO
7. **异步任务**: 后端 → Celery → Worker
8. **监控数据**: 所有服务 → Prometheus → Grafana
9. **追踪数据**: 后端 → Jaeger

## 日常运维

### 每日检查清单

- [ ] 检查所有服务状态
- [ ] 检查系统资源使用情况
- [ ] 检查错误日志
- [ ] 检查备份执行情况
- [ ] 检查监控告警
- [ ] 检查 Celery 任务队列

### 每周检查清单

- [ ] 检查磁盘空间使用
- [ ] 检查数据库性能
- [ ] 检查索引状态
- [ ] 检查 SSL 证书有效期
- [ ] 检查系统更新
- [ ] 审查访问日志

### 每月检查清单

- [ ] 执行完整备份验证
- [ ] 检查容量规划
- [ ] 审查安全策略
- [ ] 优化数据库查询
- [ ] 清理旧日志文件
- [ ] 更新依赖版本

### 服务状态检查

```bash
# 检查所有 Docker 服务
docker-compose ps

# 检查服务健康状态
docker-compose exec api curl http://localhost:8000/health
docker-compose exec postgres pg_isready
docker-compose exec redis redis-cli ping
curl http://localhost:9200/_cluster/health

# 检查 Celery 任务
curl http://localhost:5555
```

### 资源监控

```bash
# 检查 CPU 使用
docker stats --no-stream

# 检查内存使用
free -h

# 检查磁盘使用
df -h

# 检查网络连接
netstat -tulpn
```

## 监控告警

### Prometheus 监控指标

#### 应用指标

- `http_requests_total`: HTTP 请求总数
- `http_request_duration_seconds`: HTTP 请求耗时
- `celery_tasks_total`: Celery 任务总数
- `celery_task_duration_seconds`: Celery 任务耗时

#### 数据库指标

- `pg_stat_activity_count`: PostgreSQL 活动连接数
- `pg_stat_statements_mean_exec_time_ms`: 查询平均执行时间
- `pg_stat_replication_lag_seconds`: 复制延迟

#### 缓存指标

- `redis_memory_used_bytes`: Redis 内存使用
- `redis_connected_clients`: Redis 连接数
- `redis_keyspace_hits`: Redis 缓存命中

#### 搜索指标

- `elasticsearch_cluster_health_status`: ES 集群健康状态
- `elasticsearch_jvm_memory_used_bytes`: ES JVM 内存使用
- `elasticsearch_indices_docs_count`: ES 文档数量

#### 存储指标

- `minio_disk_storage_used_bytes`: MinIO 磁盘使用
- `minio_disk_storage_total_bytes`: MinIO 磁盘总量

### Grafana 仪表板

#### 系统概览仪表板

- API 请求速率
- API 响应时间
- API 错误率
- 数据库连接数
- Redis 内存使用
- Elasticsearch 堆内存
- MinIO 磁盘使用

#### 应用性能仪表板

- 请求延迟分布
- 端点性能排行
- 数据库查询性能
- 缓存命中率
- 任务执行时间

#### 业务指标仪表板

- 用户活跃度
- 内容发布量
- 采集成功率
- AI 处理量
- 搜索查询量

### 告警规则

#### 高优先级告警

- API 错误率 > 5%
- API 响应时间 P99 > 1s
- 数据库连接数 > 80%
- Elasticsearch 集群不健康
- Celery Worker 下线

#### 中优先级告警

- Redis 内存使用 > 80%
- Elasticsearch 堆内存 > 85%
- MinIO 磁盘使用 > 85%
- Celery 任务积压 > 1000

#### 低优先级告警

- 磁盘空间 > 85%
- CPU 使用率 > 80%
- 内存使用率 > 85%

### 告警处理流程

1. **接收告警**: 通过 Grafana、邮件或钉钉接收告警
2. **确认问题**: 查看监控面板和日志确认问题
3. **影响评估**: 评估问题影响范围和严重程度
4. **临时处理**: 采取临时措施缓解问题
5. **根因分析**: 分析问题根本原因
6. **永久修复**: 实施永久修复方案
7. **验证测试**: 验证修复效果
8. **文档记录**: 记录问题和解决方案

## 日志管理

### 日志分类

#### 应用日志

- **位置**: Docker 容器内 `/app/logs/`
- **格式**: JSON 结构化日志
- **级别**: DEBUG, INFO, WARNING, ERROR, CRITICAL
- **保留**: 30 天

#### 访问日志

- **位置**: Nginx `/var/log/nginx/`
- **格式**: Combined 日志格式
- **保留**: 90 天

#### 系统日志

- **位置**: `/var/log/`
- **格式**: 系统标准日志
- **保留**: 7 天

### 日志查看

```bash
# 查看应用日志
docker-compose logs -f api

# 查看特定级别日志
docker-compose logs api | grep ERROR

# 查看最近 100 行日志
docker-compose logs --tail=100 api

# 查看特定时间段日志
docker-compose logs --since=1h api

# 查看访问日志
docker-compose exec nginx tail -f /var/log/nginx/access.log
```

### 日志分析

```bash
# 统计错误数量
docker-compose logs api | grep ERROR | wc -l

# 统计最慢的请求
docker-compose logs api | grep "duration_ms" | sort -t= -k2 -nr | head -10

# 统计 API 调用次数
docker-compose logs api | grep "GET /api" | awk '{print $7}' | sort | uniq -c | sort -nr
```

### 日志归档

```bash
# 创建日志归档脚本
cat > /usr/local/bin/archive-logs.sh << 'EOF'
#!/bin/bash
DATE=$(date +%Y%m%d)
BACKUP_DIR=/backup/logs
mkdir -p $BACKUP_DIR

# 归档应用日志
docker-compose logs api > $BACKUP_DIR/api_$DATE.log
docker-compose logs celery-worker > $BACKUP_DIR/celery_$DATE.log

# 归档访问日志
docker-compose exec nginx cat /var/log/nginx/access.log > $BACKUP_DIR/nginx_$DATE.log

# 压缩旧日志
find $BACKUP_DIR -name "*.log" -mtime +7 -gzip
EOF

chmod +x /usr/local/bin/archive-logs.sh

# 添加定时任务
crontab -e
0 1 * * * /usr/local/bin/archive-logs.sh
```

## 备份恢复

### 备份策略

#### PostgreSQL 备份

- **频率**: 每天凌晨 2 点
- **保留**: 7 天
- **方式**: pg_dump 全量备份
- **存储**: MinIO

#### Elasticsearch 备份

- **频率**: 每天凌晨 3 点
- **保留**: 7 天
- **方式**: Snapshot 快照
- **存储**: MinIO

#### MinIO 备份

- **频率**: 每天凌晨 4 点
- **保留**: 30 天
- **方式**: mc mirror 同步
- **存储**: 异地存储

#### 配置备份

- **频率**: 每次变更后
- **保留**: 永久
- **方式**: Git 版本控制
- **存储**: Git 仓库

### 手动备份

```bash
# PostgreSQL 备份
docker-compose exec postgres pg_dump -U wxai wxai | gzip > backup_$(date +%Y%m%d).sql.gz

# Elasticsearch 快照
curl -X PUT "localhost:9200/_snapshot/wxai_backup_repo/manual_snapshot_$(date +%Y%m%d)?wait_for_completion=true"

# MinIO 备份
mc mirror minio/wxai /backup/minio_$(date +%Y%m%d)

# 配置备份
tar -czf config_$(date +%Y%m%d).tar.gz .env nginx/ monitoring/
```

### 恢复操作

```bash
# PostgreSQL 恢复
gunzip < backup_20240101.sql.gz | docker-compose exec -T postgres psql -U wxai wxai

# Elasticsearch 恢复
curl -X POST "localhost:9200/_snapshot/wxai_backup_repo/snapshot_20240101/_restore"

# MinIO 恢复
mc mirror /backup/minio_20240101 minio/wxai

# 配置恢复
tar -xzf config_20240101.tar.gz
```

### 备份验证

```bash
# 验证 PostgreSQL 备份
docker-compose exec -T postgres psql -U wxai wxai < backup_test.sql
docker-compose exec postgres psql -U wxai wxai -c "SELECT COUNT(*) FROM users;"

# 验证 Elasticsearch 快照
curl -X GET "localhost:9200/_snapshot/wxai_backup_repo/_all"

# 验证 MinIO 备份
mc ls minio/wxai-backups
```

## 性能优化

### 数据库优化

#### 索引优化

```sql
-- 查看慢查询
SELECT query, mean_exec_time, calls
FROM pg_stat_statements
ORDER BY mean_exec_time DESC
LIMIT 10;

-- 创建索引
CREATE INDEX CONCURRENTLY idx_blogs_slug ON blogs(slug);
CREATE INDEX CONCURRENTLY idx_news_articles_status ON news_articles(status);
CREATE INDEX CONCURRENTLY idx_news_articles_created_at ON news_articles(created_at DESC);

-- 重建索引
REINDEX INDEX CONCURRENTLY idx_blogs_slug;
```

#### 查询优化

```sql
-- 分析查询计划
EXPLAIN ANALYZE SELECT * FROM blogs WHERE status = 'published' ORDER BY created_at DESC LIMIT 10;

-- 更新统计信息
ANALYZE blogs;
ANALYZE news_articles;

-- 清理死锁
VACUUM ANALYZE;
```

#### 连接池优化

```python
# 调整连接池配置
engine = create_async_engine(
    DATABASE_URL,
    pool_size=20,
    max_overflow=10,
    pool_pre_ping=True,
    pool_recycle=3600,
)
```

### 缓存优化

#### Redis 配置

```bash
# 设置最大内存
docker-compose exec redis redis-cli CONFIG SET maxmemory 2gb

# 设置淘汰策略
docker-compose exec redis redis-cli CONFIG SET maxmemory-policy allkeys-lru

# 监控缓存命中率
docker-compose exec redis redis-cli INFO stats
```

#### 缓存策略

```python
# 热数据缓存
@lru_cache(maxsize=1000)
async def get_hot_blogs():
    pass

# 查询结果缓存
async def get_blogs_with_cache():
    cache_key = "blogs:published"
    cached = await redis.get(cache_key)
    if cached:
        return json.loads(cached)
    
    blogs = await get_blogs_from_db()
    await redis.setex(cache_key, 3600, json.dumps(blogs))
    return blogs
```

### 搜索优化

#### Elasticsearch 配置

```bash
# 设置刷新间隔
curl -X PUT "localhost:9200/blogs/_settings" -H 'Content-Type: application/json' -d'
{
  "index": {
    "refresh_interval": "30s"
  }
}'

# 优化分片数量
curl -X PUT "localhost:9200/blogs/_settings" -H 'Content-Type: application/json' -d'
{
  "index": {
    "number_of_replicas": 0
  }
}'

# 优化索引映射
curl -X PUT "localhost:9200/blogs" -H 'Content-Type: application/json' -d'
{
  "settings": {
    "number_of_shards": 1,
    "number_of_replicas": 0
  }
}
'
```

### 应用优化

#### 异步处理

```python
# 使用异步任务处理耗时操作
@celery_app.task
async def process_news_article(article_id):
    # 耗时操作
    pass

# 批量处理
async def batch_process_articles(article_ids):
    tasks = [process_news_article.delay(id) for id in article_ids]
    await asyncio.gather(*tasks)
```

#### 连接复用

```python
# 使用连接池
http_client = httpx.AsyncClient(
    timeout=30.0,
    limits=httpx.Limits(max_connections=100, max_keepalive_connections=20)
)
```

## 故障处理

### 常见故障

#### 1. 服务无法启动

**症状**: Docker 容器启动失败

**排查步骤**:
```bash
# 查看容器状态
docker-compose ps

# 查看容器日志
docker-compose logs [service-name]

# 检查端口占用
netstat -tulpn | grep [port]

# 检查磁盘空间
df -h
```

**解决方案**:
- 释放端口或修改配置
- 清理磁盘空间
- 检查配置文件
- 重启服务

#### 2. 数据库连接失败

**症状**: 应用无法连接数据库

**排查步骤**:
```bash
# 检查数据库状态
docker-compose exec postgres pg_isready

# 检查连接配置
docker-compose exec api python -c "from wxai.core.config import settings; print(settings.DATABASE_URL)"

# 测试连接
docker-compose exec postgres psql -U wxai -d wxai -c "SELECT 1;"
```

**解决方案**:
- 检查数据库服务状态
- 验证连接配置
- 检查网络连接
- 重启数据库服务

#### 3. Redis 连接失败

**症状**: 缓存操作失败

**排查步骤**:
```bash
# 检查 Redis 状态
docker-compose exec redis redis-cli ping

# 检查连接配置
docker-compose exec api python -c "from wxai.core.config import settings; print(settings.REDIS_URL)"

# 检查内存使用
docker-compose exec redis redis-cli INFO memory
```

**解决方案**:
- 检查 Redis 服务状态
- 清理 Redis 内存
- 检查连接配置
- 重启 Redis 服务

#### 4. Elasticsearch 健康检查失败

**症状**: 搜索功能不可用

**排查步骤**:
```bash
# 检查 ES 状态
curl http://localhost:9200/_cluster/health

# 检查索引状态
curl http://localhost:9200/_cat/indices?v

# 检查节点状态
curl http://localhost:9200/_cat/nodes?v
```

**解决方案**:
- 检查 ES 服务状态
- 重建索引
- 清理旧数据
- 增加 ES 内存

#### 5. Celery 任务不执行

**症状**: 异步任务堆积

**排查步骤**:
```bash
# 检查 Worker 状态
docker-compose logs -f celery-worker

# 检查任务队列
curl http://localhost:5555

# 检查 Redis 连接
docker-compose exec redis redis-cli LLEN celery
```

**解决方案**:
- 重启 Worker
- 检查任务代码
- 清理死锁任务
- 增加 Worker 数量

### 应急预案

#### 服务降级

```python
# 降级策略
def get_search_results(query):
    try:
        return search_service.search(query)
    except Exception as e:
        logger.error(f"Search failed: {e}")
        # 降级到简单查询
        return simple_search(query)
```

#### 熔断机制

```python
from circuitbreaker import circuit

@circuit(failure_threshold=5, recovery_timeout=30)
async def call_external_api():
    # 外部 API 调用
    pass
```

#### 限流保护

```python
from slowapi import Limiter

limiter = Limiter(key_func=get_remote_address)

@app.get("/api/search")
@limiter.limit("100/minute")
async def search():
    pass
```

## 安全运维

### 访问控制

#### 网络安全

```bash
# 配置防火墙
ufw allow 80/tcp
ufw allow 443/tcp
ufw allow 22/tcp
ufw deny from 192.168.1.100
ufw enable
```

#### 用户权限

```sql
-- 创建只读用户
CREATE USER readonly WITH PASSWORD 'readonly_password';
GRANT CONNECT ON DATABASE wxai TO readonly;
GRANT USAGE ON SCHEMA public TO readonly;
GRANT SELECT ON ALL TABLES IN SCHEMA public TO readonly;
```

### 数据加密

#### 传输加密

```nginx
# Nginx HTTPS 配置
server {
    listen 443 ssl http2;
    ssl_certificate /etc/nginx/ssl/cert.pem;
    ssl_certificate_key /etc/nginx/ssl/key.pem;
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_ciphers HIGH:!aNULL:!MD5;
}
```

#### 存储加密

```python
# 敏感数据加密
from cryptography.fernet import Fernet

key = Fernet.generate_key()
cipher = Fernet(key)

encrypted = cipher.encrypt(b"sensitive data")
decrypted = cipher.decrypt(encrypted)
```

### 安全审计

#### 访问日志审计

```bash
# 分析异常访问
docker-compose exec nginx cat /var/log/nginx/access.log | \
  awk '$9 >= 400' | \
  awk '{print $1}' | \
  sort | uniq -c | sort -nr
```

#### 操作日志审计

```bash
# 查看用户操作日志
docker-compose logs api | grep "user_id" | grep "action"
```

### 漏洞扫描

```bash
# 使用 OWASP ZAP 扫描
docker run -t owasp/zap2docker-stable zap-baseline.py \
  -t http://localhost:8000

# 使用 Trivy 扫描镜像
trivy image wxai-api:latest
```

## 容量规划

### 资源评估

#### CPU 需求

- **基础**: 4 核心
- **推荐**: 8 核心
- **高负载**: 16 核心

#### 内存需求

- **基础**: 8GB
- **推荐**: 16GB
- **高负载**: 32GB

#### 磁盘需求

- **基础**: 50GB
- **推荐**: 100GB
- **高负载**: 500GB

#### 网络需求

- **基础**: 100Mbps
- **推荐**: 1Gbps
- **高负载**: 10Gbps

### 扩容策略

#### 水平扩容

```yaml
# 增加后端实例
api:
  deploy:
    replicas: 3

# 增加 Worker 实例
celery-worker:
  deploy:
    replicas: 5
```

#### 垂直扩容

```yaml
# 增加资源限制
api:
  deploy:
    resources:
      limits:
        cpus: '2'
        memory: 4G
```

#### 数据库扩容

```sql
-- 增加连接池
ALTER SYSTEM SET max_connections = 200;

-- 增加共享缓冲区
ALTER SYSTEM SET shared_buffers = '4GB';

-- 增加工作内存
ALTER SYSTEM SET work_mem = '256MB';
```

### 性能基准

#### API 性能

- **目标 P50**: < 100ms
- **目标 P95**: < 300ms
- **目标 P99**: < 500ms

#### 数据库性能

- **查询响应**: < 100ms
- **连接数**: < 80%
- **慢查询**: < 1%

#### 搜索性能

- **搜索响应**: < 200ms
- **索引速度**: > 1000 docs/s
- **集群健康**: green

## 工具使用

### Docker 命令

```bash
# 查看容器状态
docker-compose ps

# 查看资源使用
docker stats

# 进入容器
docker-compose exec api bash

# 重启服务
docker-compose restart [service]

# 停止服务
docker-compose stop [service]

# 删除服务
docker-compose down
```

### 数据库命令

```bash
# 连接数据库
docker-compose exec postgres psql -U wxai -d wxai

# 执行 SQL 文件
docker-compose exec -T postgres psql -U wxai -d wxai < script.sql

# 导出数据
docker-compose exec postgres pg_dump -U wxai wxai > backup.sql

# 导入数据
docker-compose exec -T postgres psql -U wxai wxai < backup.sql
```

### Redis 命令

```bash
# 连接 Redis
docker-compose exec redis redis-cli

# 查看所有键
docker-compose exec redis redis-cli KEYS '*'

# 查看键值
docker-compose exec redis redis-cli GET key

# 删除键
docker-compose exec redis redis-cli DEL key

# 清空数据库
docker-compose exec redis redis-cli FLUSHDB
```

### Elasticsearch 命令

```bash
# 查看集群健康
curl http://localhost:9200/_cluster/health

# 查看索引列表
curl http://localhost:9200/_cat/indices?v

# 查看索引映射
curl http://localhost:9200/blogs/_mapping

# 删除索引
curl -X DELETE http://localhost:9200/blogs

# 重建索引
curl -X POST http://localhost:9200/blogs/_reindex
```

## 联系支持

- **技术支持**: support@example.com
- **紧急联系**: +86-xxx-xxxx-xxxx
- **文档地址**: https://docs.example.com
- **问题反馈**: https://github.com/your-org/wxai-platform/issues
