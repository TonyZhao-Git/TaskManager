from app.api.v1 import api_v1
from app.models.user import User, Role
from app import db, jwt
from flask import request, jsonify
from flask_jwt_extended import (
    create_access_token, create_refresh_token,
    jwt_required, get_jwt_identity, get_jwt
)
import re
from datetime import datetime


# JWT 回调
@jwt.expired_token_loader
def expired_token_callback(jwt_header, jwt_payload):
    return jsonify({'success': False, 'message': 'Token已过期', 'error_code': 401}), 401


@jwt.invalid_token_loader
def invalid_token_callback(error):
    return jsonify({'success': False, 'message': '无效的Token', 'error_code': 401}), 401


@jwt.unauthorized_loader
def missing_token_callback(error):
    return jsonify({'success': False, 'message': '缺少认证Token', 'error_code': 401}), 401


def validate_email(email):
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return re.match(pattern, email) is not None


def validate_password(password):
    if len(password) < 8:
        return False, '密码长度至少8位'
    if not re.search(r'[A-Z]', password):
        return False, '密码需包含大写字母'
    if not re.search(r'[a-z]', password):
        return False, '密码需包含小写字母'
    if not re.search(r'[0-9]', password):
        return False, '密码需包含数字'
    return True, ''


# ========== 注册 ==========
@api_v1.route('/auth/register', methods=['POST'])
def register():
    data = request.get_json()
    if not data:
        return jsonify({'success': False, 'message': '请求数据无效'}), 400

    username = data.get('username', '').strip()
    email = data.get('email', '').strip()
    password = data.get('password', '')

    if not username or not email or not password:
        return jsonify({'success': False, 'message': '用户名、邮箱和密码不能为空'}), 400

    if len(username) < 3 or len(username) > 50:
        return jsonify({'success': False, 'message': '用户名长度需在3-50之间'}), 400

    if not validate_email(email):
        return jsonify({'success': False, 'message': '邮箱格式无效'}), 400

    valid, msg = validate_password(password)
    if not valid:
        return jsonify({'success': False, 'message': msg}), 400

    if User.query.filter_by(username=username).first():
        return jsonify({'success': False, 'message': '用户名已存在'}), 409

    if User.query.filter_by(email=email).first():
        return jsonify({'success': False, 'message': '邮箱已被注册'}), 409

    # 获取默认角色
    user_role = Role.query.filter_by(name='user').first()
    if not user_role:
        user_role = Role(name='user', description='普通用户')
        db.session.add(user_role)
        db.session.commit()

    user = User(username=username, email=email)
    user.set_password(password)
    user.roles.append(user_role)
    db.session.add(user)
    db.session.commit()

    access_token = create_access_token(identity=str(user.id))
    refresh_token = create_refresh_token(identity=str(user.id))

    return jsonify({
        'success': True,
        'message': '注册成功',
        'data': {
            'user': user.to_dict(),
            'access_token': access_token,
            'refresh_token': refresh_token
        }
    }), 201


# ========== 登录 ==========
@api_v1.route('/auth/login', methods=['POST'])
def login():
    data = request.get_json()
    if not data:
        return jsonify({'success': False, 'message': '请求数据无效'}), 400

    login_name = data.get('username', '').strip()
    password = data.get('password', '')
    remember = data.get('remember', False)

    if not login_name or not password:
        return jsonify({'success': False, 'message': '用户名和密码不能为空'}), 400

    user = User.query.filter(
        (User.username == login_name) | (User.email == login_name)
    ).first()

    if not user or not user.check_password(password):
        return jsonify({'success': False, 'message': '用户名或密码错误'}), 401

    if not user.is_active:
        return jsonify({'success': False, 'message': '账号已被禁用'}), 403

    user.last_login = datetime.utcnow()
    db.session.commit()

    access_token = create_access_token(identity=str(user.id))
    refresh_token = create_refresh_token(identity=str(user.id))

    return jsonify({
        'success': True,
        'message': '登录成功',
        'data': {
            'user': user.to_dict(),
            'access_token': access_token,
            'refresh_token': refresh_token
        }
    })


# ========== 刷新Token ==========
@api_v1.route('/auth/refresh', methods=['POST'])
@jwt_required(refresh=True)
def refresh():
    current_user_id = get_jwt_identity()
    access_token = create_access_token(identity=current_user_id)
    return jsonify({
        'success': True,
        'data': {'access_token': access_token}
    })


# ========== 获取当前用户信息 ==========
@api_v1.route('/auth/me', methods=['GET'])
@jwt_required()
def get_me():
    user_id = int(get_jwt_identity())
    user = User.query.get(user_id)
    if not user:
        return jsonify({'success': False, 'message': '用户不存在'}), 404
    return jsonify({'success': True, 'data': user.to_dict()})


# ========== 修改密码 ==========
@api_v1.route('/auth/change-password', methods=['POST'])
@jwt_required()
def change_password():
    data = request.get_json()
    user_id = int(get_jwt_identity())
    user = User.query.get(user_id)

    old_password = data.get('old_password', '')
    new_password = data.get('new_password', '')

    if not user.check_password(old_password):
        return jsonify({'success': False, 'message': '原密码错误'}), 400

    valid, msg = validate_password(new_password)
    if not valid:
        return jsonify({'success': False, 'message': msg}), 400

    user.set_password(new_password)
    db.session.commit()
    return jsonify({'success': True, 'message': '密码修改成功'})


# ========== 密码找回请求 ==========
@api_v1.route('/auth/forgot-password', methods=['POST'])
def forgot_password():
    data = request.get_json()
    email = data.get('email', '').strip()

    user = User.query.filter_by(email=email).first()
    if not user:
        # 安全考虑，不暴露邮箱是否存在
        return jsonify({'success': True, 'message': '如果该邮箱已注册，重置链接已发送'}), 200

    # 生成重置Token（实际项目中应发送邮件）
    reset_token = create_access_token(
        identity=str(user.id),
        additional_claims={'reset_password': True}
    )

    return jsonify({
        'success': True,
        'message': '如果该邮箱已注册，重置链接已发送',
        'data': {'reset_token': reset_token}  # 开发环境直接返回，生产环境应发邮件
    })


# ========== 重置密码 ==========
@api_v1.route('/auth/reset-password', methods=['POST'])
@jwt_required()
def reset_password():
    claims = get_jwt()
    if not claims.get('reset_password'):
        return jsonify({'success': False, 'message': '无效的重置Token'}), 400

    data = request.get_json()
    new_password = data.get('new_password', '')

    valid, msg = validate_password(new_password)
    if not valid:
        return jsonify({'success': False, 'message': msg}), 400

    user_id = int(get_jwt_identity())
    user = User.query.get(user_id)
    user.set_password(new_password)
    db.session.commit()

    return jsonify({'success': True, 'message': '密码重置成功'})
