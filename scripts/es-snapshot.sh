#!/bin/bash

# Elasticsearch 快照脚本
# 用途：定时创建 Elasticsearch 索引快照到 MinIO

set -e

# 配置
ES_URL="${ES_URL:-http://elasticsearch:9200}"
REPO_NAME="wxai_backup_repo"
REPO_TYPE="s3"
SNAPSHOT_NAME="wxai_snapshot_$(date +%Y%m%d_%H%M%S)"
RETENTION_DAYS=7

# MinIO S3 兼容配置
S3_ENDPOINT="${S3_ENDPOINT:-http://minio:9000}"
S3_BUCKET="${S3_BUCKET:-wxai-es-snapshots}"
S3_ACCESS_KEY="${S3_ACCESS_KEY:-wxai}"
S3_SECRET_KEY="${S3_SECRET_KEY:-wxai_minio_password}"

echo "开始创建 Elasticsearch 快照: $SNAPSHOT_NAME"

# 注册 S3 仓库（如果不存在）
echo "注册 S3 快照仓库"
curl -s -X PUT "$ES_URL/_snapshot/$REPO_NAME" \
  -H 'Content-Type: application/json' \
  -d "{
    \"type\": \"$REPO_TYPE\",
    \"settings\": {
      \"endpoint\": \"$S3_ENDPOINT\",
      \"bucket\": \"$S3_BUCKET\",
      \"access_key\": \"$S3_ACCESS_KEY\",
      \"secret_key\": \"$S3_SECRET_KEY\",
      \"compress\": true
    }
  }" || echo "仓库可能已存在，继续执行"

# 创建快照
echo "创建快照: $SNAPSHOT_NAME"
curl -s -X PUT "$ES_URL/_snapshot/$REPO_NAME/$SNAPSHOT_NAME?wait_for_completion=true" \
  -H 'Content-Type: application/json' \
  -d '{
    "indices": "*",
    "ignore_unavailable": true,
    "include_global_state": false,
    "metadata": {
      "taken_by": "es-snapshot.sh",
      "taken_because": "scheduled backup"
    }
  }'

# 清理旧快照
echo "清理 $RETENTION_DAYS 天前的旧快照"
OLD_SNAPSHOTS=$(curl -s -X GET "$ES_URL/_snapshot/$REPO_NAME/_all" | \
  jq -r ".snapshots[] | select(.state == \"SUCCESS\") | select(.start_time_in_millis < $(($(date +%s) - RETENTION_DAYS * 86400)) * 1000) | .snapshot")

for snapshot in $OLD_SNAPSHOTS; do
  echo "删除快照: $snapshot"
  curl -s -X DELETE "$ES_URL/_snapshot/$REPO_NAME/$snapshot"
done

echo "快照完成: $SNAPSHOT_NAME"

# 记录日志
echo "$(date -Iseconds) - Snapshot completed: $SNAPSHOT_NAME" >> /var/log/es-snapshot.log
