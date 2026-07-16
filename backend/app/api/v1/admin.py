from app.api.v1 import api_v1
from app.models.user import User, Role
from app.models.log import OperationLog
from app.utils.auth import admin_required
from app import db
from flask import request, jsonify
from sqlalchemy import func
from datetime import datetime


# ========== 获取所有用户（管理员） ==========
@api_v1.route('/admin/users', methods=['GET'])
@admin_required
def get_users():
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    search = request.args.get('search', '')

    query = User.query
    if search:
        query = query.filter(
            (User.username.ilike(f'%{search}%')) | (User.email.ilike(f'%{search}%'))
        )

    pagination = query.paginate(page=page, per_page=per_page)
    users = pagination.items

    return jsonify({
        'success': True,
        'data': {
            'users': [user.to_dict() for user in users],
            'total': pagination.total,
            'page': page,
            'per_page': per_page
        }
    })


# ========== 获取单个用户（管理员） ==========
@api_v1.route('/admin/users/<int:user_id>', methods=['GET'])
@admin_required
def get_user(user_id):
    user = User.query.get(user_id)
    if not user:
        return jsonify({'success': False, 'message': '用户不存在'}), 404
    return jsonify({'success': True, 'data': user.to_dict()})


# ========== 创建用户（管理员） ==========
@api_v1.route('/admin/users', methods=['POST'])
@admin_required
def create_user():
    data = request.get_json()
    username = data.get('username', '').strip()
    email = data.get('email', '').strip()
    password = data.get('password', '')
    role_name = data.get('role', 'user')

    if not username or not email or not password:
        return jsonify({'success': False, 'message': '用户名、邮箱和密码不能为空'}), 400

    if User.query.filter_by(username=username).first():
        return jsonify({'success': False, 'message': '用户名已存在'}), 409

    if User.query.filter_by(email=email).first():
        return jsonify({'success': False, 'message': '邮箱已被注册'}), 409

    role = Role.query.filter_by(name=role_name).first()
    if not role:
        return jsonify({'success': False, 'message': '角色不存在'}), 400

    user = User(username=username, email=email)
    user.set_password(password)
    user.roles.append(role)
    db.session.add(user)
    db.session.commit()

    return jsonify({
        'success': True,
        'message': '用户创建成功',
        'data': user.to_dict()
    }), 201


# ========== 更新用户（管理员） ==========
@api_v1.route('/admin/users/<int:user_id>', methods=['PUT'])
@admin_required
def update_user(user_id):
    user = User.query.get(user_id)
    if not user:
        return jsonify({'success': False, 'message': '用户不存在'}), 404

    data = request.get_json()

    if 'username' in data:
        username = data['username'].strip()
        if username != user.username and User.query.filter_by(username=username).first():
            return jsonify({'success': False, 'message': '用户名已存在'}), 409
        user.username = username

    if 'email' in data:
        email = data['email'].strip()
        if email != user.email and User.query.filter_by(email=email).first():
            return jsonify({'success': False, 'message': '邮箱已被注册'}), 409
        user.email = email

    if 'password' in data and data['password']:
        user.set_password(data['password'])

    if 'is_active' in data:
        user.is_active = data['is_active']

    if 'role' in data:
        role = Role.query.filter_by(name=data['role']).first()
        if not role:
            return jsonify({'success': False, 'message': '角色不存在'}), 400
        user.roles = [role]

    db.session.commit()

    return jsonify({'success': True, 'message': '用户更新成功', 'data': user.to_dict()})


# ========== 删除用户（管理员） ==========
@api_v1.route('/admin/users/<int:user_id>', methods=['DELETE'])
@admin_required
def delete_user(user_id):
    user = User.query.get(user_id)
    if not user:
        return jsonify({'success': False, 'message': '用户不存在'}), 404

    if user.is_admin:
        return jsonify({'success': False, 'message': '不能删除管理员账户'}), 400

    db.session.delete(user)
    db.session.commit()

    return jsonify({'success': True, 'message': '用户删除成功'})


# ========== 获取操作日志（管理员） ==========
@api_v1.route('/admin/logs', methods=['GET'])
@admin_required
def get_logs():
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    user_id = request.args.get('user_id', type=int)
    module = request.args.get('module')
    action = request.args.get('action')
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')

    query = OperationLog.query

    if user_id:
        query = query.filter_by(user_id=user_id)
    if module:
        query = query.filter_by(module=module)
    if action:
        query = query.filter_by(action=action)
    if start_date:
        try:
            start = datetime.fromisoformat(start_date)
            query = query.filter(OperationLog.created_at >= start)
        except ValueError:
            pass
    if end_date:
        try:
            end = datetime.fromisoformat(end_date)
            query = query.filter(OperationLog.created_at <= end)
        except ValueError:
            pass

    query = query.order_by(OperationLog.created_at.desc())
    pagination = query.paginate(page=page, per_page=per_page)
    logs = pagination.items

    return jsonify({
        'success': True,
        'data': {
            'logs': [log.to_dict() for log in logs],
            'total': pagination.total,
            'page': page,
            'per_page': per_page
        }
    })


# ========== 获取日志统计（管理员） ==========
@api_v1.route('/admin/logs/stats', methods=['GET'])
@admin_required
def get_log_stats():
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')

    query = OperationLog.query

    if start_date:
        try:
            start = datetime.fromisoformat(start_date)
            query = query.filter(OperationLog.created_at >= start)
        except ValueError:
            pass
    if end_date:
        try:
            end = datetime.fromisoformat(end_date)
            query = query.filter(OperationLog.created_at <= end)
        except ValueError:
            pass

    total = query.count()
    success_count = query.filter_by(success=True).count()
    failed_count = query.filter_by(success=False).count()

    # 按模块统计
    module_stats = db.session.query(
        OperationLog.module,
        func.count(OperationLog.id)
    ).group_by(OperationLog.module).all()

    # 按操作类型统计
    action_stats = db.session.query(
        OperationLog.action,
        func.count(OperationLog.id)
    ).group_by(OperationLog.action).all()

    return jsonify({
        'success': True,
        'data': {
            'total': total,
            'success_count': success_count,
            'failed_count': failed_count,
            'module_stats': {m: c for m, c in module_stats},
            'action_stats': {a: c for a, c in action_stats}
        }
    })


# ========== 获取角色列表（管理员） ==========
@api_v1.route('/admin/roles', methods=['GET'])
@admin_required
def get_roles():
    roles = Role.query.all()
    return jsonify({
        'success': True,
        'data': [role.to_dict() for role in roles]
    })


# ========== 创建角色（管理员） ==========
@api_v1.route('/admin/roles', methods=['POST'])
@admin_required
def create_role():
    data = request.get_json()
    name = data.get('name', '').strip()
    description = data.get('description', '').strip()

    if not name:
        return jsonify({'success': False, 'message': '角色名称不能为空'}), 400

    if Role.query.filter_by(name=name).first():
        return jsonify({'success': False, 'message': '角色已存在'}), 409

    role = Role(name=name, description=description)
    db.session.add(role)
    db.session.commit()

    return jsonify({
        'success': True,
        'message': '角色创建成功',
        'data': role.to_dict()
    }), 201


# ========== 删除角色（管理员） ==========
@api_v1.route('/admin/roles/<int:role_id>', methods=['DELETE'])
@admin_required
def delete_role(role_id):
    role = Role.query.get(role_id)
    if not role:
        return jsonify({'success': False, 'message': '角色不存在'}), 404

    # 不能删除管理员和普通用户角色
    if role.name in ['admin', 'user']:
        return jsonify({'success': False, 'message': '不能删除系统内置角色'}), 400

    # 检查是否有用户使用该角色
    if role.users.count() > 0:
        return jsonify({'success': False, 'message': '该角色仍有用户使用'}), 400

    db.session.delete(role)
    db.session.commit()

    return jsonify({'success': True, 'message': '角色删除成功'})

