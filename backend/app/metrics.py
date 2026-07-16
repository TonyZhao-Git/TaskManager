import os
from prometheus_flask_exporter.multiprocess import GunicornInternalPrometheusMetrics


def init_metrics(app):
    # Gunicorn 多 worker 模式需要 PROMETHEUS_MULTIPROC_DIR 环境变量
    # 必须在进程启动前设置（通过 docker-compose.yml 的 environment 配置）
    prometheus_multiproc_dir = os.environ.get('PROMETHEUS_MULTIPROC_DIR')
    if not prometheus_multiproc_dir:
        # 兜底：如果环境变量未设置，使用临时目录
        import tempfile
        prometheus_multiproc_dir = os.path.join(tempfile.gettempdir(), 'prometheus_multiproc')
        os.makedirs(prometheus_multiproc_dir, exist_ok=True)
        os.environ['PROMETHEUS_MULTIPROC_DIR'] = prometheus_multiproc_dir

    metrics = GunicornInternalPrometheusMetrics(
        app,
        group_by='endpoint',
        buckets=[0.05, 0.1, 0.25, 0.5, 1, 2.5, 5, 10],
        path='/metrics',
        export_defaults=True,
    )

    metrics.info('taskmanager_info', 'TaskManager application info', version='1.0')

    return metrics