from functools import wraps
from flask import request
from flask_jwt_extended import get_jwt_identity, jwt_required
from flask import jsonify
from app.models.user import User


def admin_required(fn):
    """管理员权限装饰器"""
    @wraps(fn)
    @jwt_required()
    def wrapper(*args, **kwargs):
        try:
            user_id = int(get_jwt_identity())
            user = User.query.get(user_id)
            if not user or not user.is_admin:
                return jsonify({
                    'success': False,
                    'message': '需要管理员权限',
                    'error_code': 403
                }), 403
            return fn(*args, **kwargs)
        except Exception:
            return jsonify({
                'success': False,
                'message': '需要管理员权限',
                'error_code': 403
            }), 403
    return wrapper


def permission_required(permission):
    """权限检查装饰器"""
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            try:
                user_id = int(get_jwt_identity())
                user = User.query.get(user_id)
                if not user:
                    return jsonify({
                        'success': False,
                        'message': '用户不存在',
                        'error_code': 404
                    }), 404

                # 管理员拥有所有权限
                if user.is_admin:
                    return fn(*args, **kwargs)

                # 检查权限
                permissions = get_user_permissions(user)
                if permission not in permissions:
                    return jsonify({
                        'success': False,
                        'message': '权限不足',
                        'error_code': 403
                    }), 403

                return fn(*args, **kwargs)
            except Exception:
                return jsonify({
                    'success': False,
                    'message': '权限验证失败',
                    'error_code': 403
                }), 403
        return wrapper
    return decorator


def get_user_permissions(user):
    """获取用户权限列表"""
    if user.is_admin:
        return ['admin', 'view_all', 'edit_all', 'delete_all', 'manage_users']

    # 普通用户权限
    return ['view_tasks', 'edit_tasks', 'delete_tasks', 'create_tasks']


def get_client_ip():
    """获取客户端IP地址"""
    if request.headers.get('X-Forwarded-For'):
        return request.headers['X-Forwarded-For'].split(',')[0].strip()
    if request.headers.get('X-Real-IP'):
        return request.headers['X-Real-IP']
    return request.remote_addr
