from app.api.v1 import api_v1
from app.models.task import Task
from app.models.user import User
from app import db, cache
from app.utils.logger import log_operation
from flask import request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from datetime import datetime


# ========== 创建任务 ==========
@api_v1.route('/tasks', methods=['POST'])
@jwt_required()
@log_operation('create', 'tasks')
def create_task():
    data = request.get_json()
    user_id = int(get_jwt_identity())

    name = data.get('name', '').strip()
    description = data.get('description', '').strip()
    start_date = data.get('start_date')
    end_date = data.get('end_date')
    priority = data.get('priority', 'medium')

    if not name:
        return jsonify({'success': False, 'message': '任务名称不能为空'}), 400

    if priority not in ['low', 'medium', 'high', 'urgent']:
        return jsonify({'success': False, 'message': '无效的优先级'}), 400

    try:
        if start_date:
            start_date = datetime.fromisoformat(start_date)
        if end_date:
            end_date = datetime.fromisoformat(end_date)
    except (ValueError, TypeError):
        return jsonify({'success': False, 'message': '日期格式无效'}), 400

    if start_date and end_date and start_date > end_date:
        return jsonify({'success': False, 'message': '开始日期不能晚于结束日期'}), 400

    task = Task(
        name=name,
        description=description,
        start_date=start_date,
        end_date=end_date,
        priority=priority,
        user_id=user_id
    )
    db.session.add(task)
    db.session.commit()

    # 清除用户任务列表缓存
    cache.delete(f'user_tasks_{user_id}')

    return jsonify({
        'success': True,
        'message': '任务创建成功',
        'data': task.to_dict()
    }), 201


# ========== 获取任务列表 ==========
@api_v1.route('/tasks', methods=['GET'])
@jwt_required()
def get_tasks():
    user_id = int(get_jwt_identity())

    # 筛选参数
    status = request.args.get('status')
    priority = request.args.get('priority')
    search = request.args.get('search', '').strip()
    sort_by = request.args.get('sort_by', 'created_at')
    sort_order = request.args.get('sort_order', 'desc')
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    archived = request.args.get('archived', 'false')

    query = Task.query.filter_by(user_id=user_id)

    if archived == 'true':
        query = query.filter(Task.status == 'archived')
    else:
        query = query.filter(Task.status != 'archived')

    if status:
        query = query.filter(Task.status == status)
    if priority:
        query = query.filter(Task.priority == priority)
    if search:
        query = query.filter(Task.name.ilike(f'%{search}%'))

    # 排序
    valid_sorts = ['created_at', 'start_date', 'end_date', 'priority', 'progress']
    if sort_by in valid_sorts:
        sort_col = getattr(Task, sort_by, Task.created_at)
        if sort_order == 'asc':
            query = query.order_by(sort_col.asc())
        else:
            query = query.order_by(sort_col.desc())

    # 分页
    pagination = query.paginate(page=page, per_page=per_page, error_out=False)
    tasks = pagination.items

    return jsonify({
        'success': True,
        'data': {
            'tasks': [t.to_dict() for t in tasks],
            'total': pagination.total,
            'page': page,
            'per_page': per_page,
            'pages': pagination.pages
        }
    })


# ========== 获取单个任务 ==========
@api_v1.route('/tasks/<int:task_id>', methods=['GET'])
@jwt_required()
@cache.cached(timeout=60, query_string=True)
def get_task(task_id):
    user_id = int(get_jwt_identity())
    task = Task.query.filter_by(id=task_id, user_id=user_id).first()
    if not task:
        return jsonify({'success': False, 'message': '任务不存在'}), 404

    return jsonify({'success': True, 'data': task.to_dict(include_nodes=True)})


# ========== 更新任务 ==========
@api_v1.route('/tasks/<int:task_id>', methods=['PUT'])
@jwt_required()
@log_operation('update', 'tasks')
def update_task(task_id):
    user_id = int(get_jwt_identity())
    task = Task.query.filter_by(id=task_id, user_id=user_id).first()
    if not task:
        return jsonify({'success': False, 'message': '任务不存在'}), 404

    data = request.get_json()

    if 'name' in data:
        task.name = data['name'].strip()
    if 'description' in data:
        task.description = data['description'].strip()
    if 'priority' in data:
        if data['priority'] not in ['low', 'medium', 'high', 'urgent']:
            return jsonify({'success': False, 'message': '无效的优先级'}), 400
        task.priority = data['priority']
    if 'status' in data:
        if data['status'] not in ['pending', 'in_progress', 'completed', 'archived']:
            return jsonify({'success': False, 'message': '无效的状态'}), 400
        task.status = data['status']
    if 'start_date' in data:
        try:
            task.start_date = datetime.fromisoformat(data['start_date']) if data['start_date'] else None
        except (ValueError, TypeError):
            return jsonify({'success': False, 'message': '开始日期格式无效'}), 400
    if 'end_date' in data:
        try:
            task.end_date = datetime.fromisoformat(data['end_date']) if data['end_date'] else None
        except (ValueError, TypeError):
            return jsonify({'success': False, 'message': '结束日期格式无效'}), 400

    db.session.commit()
    cache.delete(f'user_tasks_{user_id}')

    return jsonify({'success': True, 'message': '任务更新成功', 'data': task.to_dict()})


# ========== 删除任务 ==========
@api_v1.route('/tasks/<int:task_id>', methods=['DELETE'])
@jwt_required()
@log_operation('delete', 'tasks')
def delete_task(task_id):
    user_id = int(get_jwt_identity())
    task = Task.query.filter_by(id=task_id, user_id=user_id).first()
    if not task:
        return jsonify({'success': False, 'message': '任务不存在'}), 404

    db.session.delete(task)
    db.session.commit()
    cache.delete(f'user_tasks_{user_id}')

    return jsonify({'success': True, 'message': '任务删除成功'})


# ========== 归档任务 ==========
@api_v1.route('/tasks/<int:task_id>/archive', methods=['POST'])
@jwt_required()
def archive_task(task_id):
    user_id = int(get_jwt_identity())
    task = Task.query.filter_by(id=task_id, user_id=user_id).first()
    if not task:
        return jsonify({'success': False, 'message': '任务不存在'}), 404

    task.status = 'archived'
    db.session.commit()
    cache.delete(f'user_tasks_{user_id}')

    return jsonify({'success': True, 'message': '任务已归档', 'data': task.to_dict()})
