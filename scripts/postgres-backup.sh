#!/bin/bash

# PostgreSQL 备份脚本
# 用途：定时备份 PostgreSQL 数据库到 MinIO

set -e

# 配置
BACKUP_DIR="/tmp/backups"
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
BACKUP_FILE="wxai_backup_${TIMESTAMP}.sql.gz"
RETENTION_DAYS=7

# 数据库配置
DB_HOST="${DB_HOST:-postgres}"
DB_PORT="${DB_PORT:-5432}"
DB_NAME="${DB_NAME:-wxai}"
DB_USER="${DB_USER:-wxai}"
DB_PASSWORD="${DB_PASSWORD:-wxai_password}"

# MinIO 配置
MINIO_ENDPOINT="${MINIO_ENDPOINT:-minio:9000}"
MINIO_ACCESS_KEY="${MINIO_ACCESS_KEY:-wxai}"
MINIO_SECRET_KEY="${MINIO_SECRET_KEY:-wxai_minio_password}"
MINIO_BUCKET="${MINIO_BUCKET:-wxai-backups}"

# 创建备份目录
mkdir -p "$BACKUP_DIR"

echo "开始备份数据库: $DB_NAME"

# 执行备份
PGPASSWORD="$DB_PASSWORD" pg_dump \
  -h "$DB_HOST" \
  -p "$DB_PORT" \
  -U "$DB_USER" \
  -d "$DB_NAME" \
  --format=plain \
  --no-owner \
  --no-acl \
  --compress=9 \
  > "$BACKUP_DIR/$BACKUP_FILE"

# 检查备份文件
if [ ! -f "$BACKUP_DIR/$BACKUP_FILE" ]; then
  echo "错误: 备份文件未生成"
  exit 1
fi

# 上传到 MinIO
echo "上传备份到 MinIO: $MINIO_BUCKET/$BACKUP_FILE"

mc alias set wxai-minio "http://$MINIO_ENDPOINT" "$MINIO_ACCESS_KEY" "$MINIO_SECRET_KEY"

# 确保存储桶存在
mc mb "wxai-minio/$MINIO_BUCKET" --ignore-existing

# 上传文件
mc cp "$BACKUP_DIR/$BACKUP_FILE" "wxai-minio/$MINIO_BUCKET/$BACKUP_FILE"

# 清理本地文件
rm -f "$BACKUP_DIR/$BACKUP_FILE"

# 清理旧备份（保留最近 N 天）
echo "清理 $RETENTION_DAYS 天前的旧备份"
mc find "wxai-minio/$MINIO_BUCKET" --older-than "${RETENTION_DAYS}d" --delete

echo "备份完成: $BACKUP_FILE"

# 记录备份日志
echo "$(date -Iseconds) - Backup completed: $BACKUP_FILE" >> /var/log/postgres-backup.log
