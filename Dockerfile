FROM python:3.11-slim-bookworm

# 设置工作目录
WORKDIR /app

# 安装系统依赖（使用 Bookworm 稳定源 + 重试机制）
RUN for i in 1 2 3; do \
      apt-get update && \
      apt-get install -y --no-install-recommends \
        gcc g++ curl && \
      break || sleep 5; \
    done && \
    rm -rf /var/lib/apt/lists/*

# 复制依赖文件和 README（pip install 需要）
COPY pyproject.toml README.md ./

# 复制源码（editable install 需要源码存在）
COPY src/ ./src/
COPY alembic/ ./alembic/
COPY alembic.ini ./

# 安装 Python 依赖
RUN pip install --no-cache-dir -e ".[dev]"

# 安装 Playwright 浏览器
RUN playwright install chromium
RUN playwright install-deps chromium

# 暴露端口
EXPOSE 8000

# 健康检查
HEALTHCHECK --interval=30s --timeout=10s --start-period=10s --retries=3 \
  CMD curl -f http://localhost:8000/health || exit 1

# 启动命令
CMD ["uvicorn", "wxai.main:app", "--host", "0.0.0.0", "--port", "8000"]
