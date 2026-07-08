"""性能监控指标"""

from prometheus_client import Counter, Histogram, Gauge, Info
from prometheus_client.registry import CollectorRegistry
from typing import Optional
import structlog

logger = structlog.get_logger(__name__)


# 自定义指标注册表
registry = CollectorRegistry()


# HTTP 请求指标
http_requests_total = Counter(
    'http_requests_total',
    'Total HTTP requests',
    ['method', 'endpoint', 'status_code'],
    registry=registry
)

http_request_duration_seconds = Histogram(
    'http_request_duration_seconds',
    'HTTP request duration in seconds',
    ['method', 'endpoint'],
    buckets=(0.005, 0.01, 0.025, 0.05, 0.075, 0.1, 0.25, 0.5, 0.75, 1.0, 2.5, 5.0, 7.5, 10.0),
    registry=registry
)

http_requests_in_progress = Gauge(
    'http_requests_in_progress',
    'Number of HTTP requests in progress',
    ['method', 'endpoint'],
    registry=registry
)


# 数据库查询指标
db_query_duration_seconds = Histogram(
    'db_query_duration_seconds',
    'Database query duration in seconds',
    ['operation', 'table'],
    buckets=(0.001, 0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0),
    registry=registry
)

db_query_total = Counter(
    'db_query_total',
    'Total database queries',
    ['operation', 'table', 'status'],
    registry=registry
)

db_connections_active = Gauge(
    'db_connections_active',
    'Number of active database connections',
    registry=registry
)

db_connections_idle = Gauge(
    'db_connections_idle',
    'Number of idle database connections',
    registry=registry
)


# Redis 操作指标
redis_operation_duration_seconds = Histogram(
    'redis_operation_duration_seconds',
    'Redis operation duration in seconds',
    ['operation'],
    buckets=(0.001, 0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0),
    registry=registry
)

redis_operation_total = Counter(
    'redis_operation_total',
    'Total Redis operations',
    ['operation', 'status'],
    registry=registry
)

redis_cache_hits = Counter(
    'redis_cache_hits',
    'Redis cache hits',
    ['key_prefix'],
    registry=registry
)

redis_cache_misses = Counter(
    'redis_cache_misses',
    'Redis cache misses',
    ['key_prefix'],
    registry=registry
)


# Elasticsearch 操作指标
es_query_duration_seconds = Histogram(
    'es_query_duration_seconds',
    'Elasticsearch query duration in seconds',
    ['index', 'query_type'],
    buckets=(0.01, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0),
    registry=registry
)

es_query_total = Counter(
    'es_query_total',
    'Total Elasticsearch queries',
    ['index', 'query_type', 'status'],
    registry=registry
)

es_index_duration_seconds = Histogram(
    'es_index_duration_seconds',
    'Elasticsearch indexing duration in seconds',
    ['index'],
    buckets=(0.01, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0),
    registry=registry
)

es_index_total = Counter(
    'es_index_total',
    'Total Elasticsearch indexing operations',
    ['index', 'status'],
    registry=registry
)


# AI 模型调用指标
ai_model_duration_seconds = Histogram(
    'ai_model_duration_seconds',
    'AI model inference duration in seconds',
    ['model', 'operation'],
    buckets=(0.1, 0.5, 1.0, 2.5, 5.0, 10.0, 30.0, 60.0),
    registry=registry
)

ai_model_total = Counter(
    'ai_model_total',
    'Total AI model calls',
    ['model', 'operation', 'status'],
    registry=registry
)

ai_model_tokens_total = Counter(
    'ai_model_tokens_total',
    'Total AI model tokens',
    ['model', 'token_type'],  # token_type: input, output
    registry=registry
)


# 工作流执行指标
workflow_execution_duration_seconds = Histogram(
    'workflow_execution_duration_seconds',
    'Workflow execution duration in seconds',
    ['workflow_id', 'workflow_name'],
    buckets=(1.0, 5.0, 10.0, 30.0, 60.0, 300.0, 600.0),
    registry=registry
)

workflow_execution_total = Counter(
    'workflow_execution_total',
    'Total workflow executions',
    ['workflow_id', 'workflow_name', 'status'],
    registry=registry
)

workflow_node_duration_seconds = Histogram(
    'workflow_node_duration_seconds',
    'Workflow node execution duration in seconds',
    ['workflow_id', 'node_name'],
    buckets=(0.1, 0.5, 1.0, 5.0, 10.0, 30.0),
    registry=registry
)


# MCP 工具调用指标
mcp_tool_duration_seconds = Histogram(
    'mcp_tool_duration_seconds',
    'MCP tool call duration in seconds',
    ['server_id', 'tool_name'],
    buckets=(0.1, 0.5, 1.0, 2.5, 5.0, 10.0),
    registry=registry
)

mcp_tool_total = Counter(
    'mcp_tool_total',
    'Total MCP tool calls',
    ['server_id', 'tool_name', 'status'],
    registry=registry
)


# 系统资源指标
system_memory_usage_bytes = Gauge(
    'system_memory_usage_bytes',
    'System memory usage in bytes',
    registry=registry
)

system_cpu_usage_percent = Gauge(
    'system_cpu_usage_percent',
    'System CPU usage percentage',
    registry=registry
)

system_disk_usage_percent = Gauge(
    'system_disk_usage_percent',
    'System disk usage percentage',
    ['mount_point'],
    registry=registry
)


# 业务指标
user_sessions_active = Gauge(
    'user_sessions_active',
    'Number of active user sessions',
    registry=registry
)

user_login_total = Counter(
    'user_login_total',
    'Total user logins',
    ['status'],
    registry=registry
)

content_published_total = Counter(
    'content_published_total',
    'Total content published',
    ['content_type', 'platform'],
    registry=registry
)

workflow_triggered_total = Counter(
    'workflow_triggered_total',
    'Total workflows triggered',
    ['workflow_type', 'trigger_type'],
    registry=registry
)


# 应用信息
app_info = Info(
    'app_info',
    'Application information',
    registry=registry
)


def init_metrics(app_name: str, app_version: str, environment: str):
    """初始化应用信息指标"""
    app_info.info({
        'name': app_name,
        'version': app_version,
        'environment': environment
    })
    logger.info("Metrics initialized", app_name=app_name, version=app_version)


def get_metrics() -> str:
    """获取 Prometheus 格式的指标"""
    from prometheus_client import generate_latest
    return generate_latest(registry)
