import os
from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_cors import CORS
from flask_jwt_extended import JWTManager
from flask_migrate import Migrate
from flask_caching import Cache
from werkzeug.middleware.proxy_fix import ProxyFix

db = SQLAlchemy()
jwt = JWTManager()
migrate = Migrate()
cache = Cache()


def create_app(config_name=None):
    app = Flask(__name__)

    # 配置
    config_name = config_name or os.getenv('FLASK_ENV', 'development')
    app.config.from_object(f'app.config.{config_name.capitalize()}Config')

    # 初始化扩展
    db.init_app(app)
    jwt.init_app(app)
    migrate.init_app(app, db)
    cache.init_app(app)
    CORS(app, supports_credentials=True)

    # 代理修复
    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)

    # 确保上传目录存在
    upload_dir = app.config.get('UPLOAD_FOLDER', 'uploads')
    os.makedirs(upload_dir, exist_ok=True)

    # 注册蓝图
    from app.api.v1 import api_v1
    app.register_blueprint(api_v1, url_prefix='/api/v1')

    # 注册 Prometheus 指标
    from app.metrics import init_metrics
    init_metrics(app)

    # 健康检查端点（无需认证，供 Docker HEALTHCHECK 和监控使用）
    @app.route('/health', methods=['GET'])
    def health_check():
        return {'status': 'ok'}, 200

    # 注册错误处理
    from app.errors import register_error_handlers
    register_error_handlers(app)

    return app
