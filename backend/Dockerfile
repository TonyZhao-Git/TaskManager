FROM python:3.11-slim AS base

# 安装系统依赖
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    default-libmysqlclient-dev \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# 安装 Python 依赖
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 复制应用代码
COPY . .

# 创建上传目录和 Prometheus 多进程目录
RUN mkdir -p uploads /tmp/prometheus_multiproc

# 设置 Prometheus 多进程环境变量（必须在 Gunicorn 启动前设置）
ENV PROMETHEUS_MULTIPROC_DIR=/tmp/prometheus_multiproc

# 非 root 用户运行
RUN groupadd -r appuser && useradd -r -g appuser -d /app appuser \
    && chown -R appuser:appuser /app /tmp/prometheus_multiproc
USER appuser

EXPOSE 5000

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:5000/health')" || exit 1

# 启动脚本：清理多进程目录后启动 Gunicorn
CMD ["sh", "-c", "rm -rf $PROMETHEUS_MULTIPROC_DIR/* && exec gunicorn --bind 0.0.0.0:5000 --workers 2 --threads 2 --timeout 120 --access-logfile - --error-logfile - --log-level warning run:app"]
