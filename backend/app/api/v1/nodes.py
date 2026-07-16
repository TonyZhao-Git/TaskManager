from app.api.v1 import api_v1
from app.models.task import Task, TaskNode
from app import db, cache
from app.utils.logger import log_operation
from flask import request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from datetime import datetime


# ========== 创建节点 ==========
@api_v1.route('/tasks/<int:task_id>/nodes', methods=['POST'])
@jwt_required()
@log_operation('create', 'nodes')
def create_node(task_id):
    user_id = int(get_jwt_identity())
    task = Task.query.filter_by(id=task_id, user_id=user_id).first()
    if not task:
        return jsonify({'success': False, 'message': '任务不存在'}), 404

    data = request.get_json()
    name = data.get('name', '').strip()
    description = data.get('description', '').strip()
    parent_id = data.get('parent_id')
    planned_date = data.get('planned_date')
    work_hours = data.get('work_hours', 0)

    if not name:
        return jsonify({'success': False, 'message': '节点名称不能为空'}), 400

    # 验证父节点
    if parent_id:
        parent = TaskNode.query.filter_by(id=parent_id, task_id=task_id).first()
        if not parent:
            return jsonify({'success': False, 'message': '父节点不存在'}), 404

    try:
        if planned_date:
            planned_date = datetime.fromisoformat(planned_date)
    except (ValueError, TypeError):
        return jsonify({'success': False, 'message': '日期格式无效'}), 400

    # 计算排序位置
    max_order = db.session.query(db.func.max(TaskNode.order)).filter_by(
        task_id=task_id, parent_id=parent_id
    ).scalar() or 0

    node = TaskNode(
        name=name,
        description=description,
        task_id=task_id,
        parent_id=parent_id,
        planned_date=planned_date,
        work_hours=work_hours,
        order=max_order + 1
    )
    db.session.add(node)
    db.session.commit()

    # 更新任务进度
    task.update_progress()
    db.session.commit()

    cache.delete(f'user_tasks_{user_id}')

    return jsonify({
        'success': True,
        'message': '节点创建成功',
        'data': node.to_dict()
    }), 201


# ========== 获取任务的所有节点 ==========
@api_v1.route('/tasks/<int:task_id>/nodes', methods=['GET'])
@jwt_required()
def get_nodes(task_id):
    user_id = int(get_jwt_identity())
    task = Task.query.filter_by(id=task_id, user_id=user_id).first()
    if not task:
        return jsonify({'success': False, 'message': '任务不存在'}), 404

    nodes = TaskNode.query.filter_by(task_id=task_id).order_by(TaskNode.order).all()

    # 构建树形结构
    node_dict = {n.id: n.to_dict() for n in nodes}
    tree = []
    for n in nodes:
        node_data = node_dict[n.id]
        node_data['children'] = []
        if n.parent_id and n.parent_id in node_dict:
            node_dict[n.parent_id].setdefault('children', []).append(node_data)
        else:
            tree.append(node_data)

    return jsonify({
        'success': True,
        'data': {
            'nodes': tree,
            'total': len(nodes)
        }
    })


# ========== 更新节点 ==========
@api_v1.route('/tasks/<int:task_id>/nodes/<int:node_id>', methods=['PUT'])
@jwt_required()
@log_operation('update', 'nodes')
def update_node(task_id, node_id):
    user_id = int(get_jwt_identity())
    task = Task.query.filter_by(id=task_id, user_id=user_id).first()
    if not task:
        return jsonify({'success': False, 'message': '任务不存在'}), 404

    node = TaskNode.query.filter_by(id=node_id, task_id=task_id).first()
    if not node:
        return jsonify({'success': False, 'message': '节点不存在'}), 404

    data = request.get_json()

    if 'name' in data:
        node.name = data['name'].strip()
    if 'description' in data:
        node.description = data['description'].strip()
    if 'completed' in data:
        node.completed = data['completed']
    if 'planned_date' in data:
        try:
            node.planned_date = datetime.fromisoformat(data['planned_date']) if data['planned_date'] else None
        except (ValueError, TypeError):
            return jsonify({'success': False, 'message': '日期格式无效'}), 400
    if 'work_hours' in data:
        node.work_hours = data['work_hours']
    if 'content' in data:
        node.content = data['content']
    if 'order' in data:
        node.order = data['order']

    db.session.commit()

    # 更新任务进度
    task.update_progress()
    db.session.commit()

    cache.delete(f'user_tasks_{user_id}')

    return jsonify({
        'success': True,
        'message': '节点更新成功',
        'data': node.to_dict()
    })


# ========== 删除节点 ==========
@api_v1.route('/tasks/<int:task_id>/nodes/<int:node_id>', methods=['DELETE'])
@jwt_required()
@log_operation('delete', 'nodes')
def delete_node(task_id, node_id):
    user_id = int(get_jwt_identity())
    task = Task.query.filter_by(id=task_id, user_id=user_id).first()
    if not task:
        return jsonify({'success': False, 'message': '任务不存在'}), 404

    node = TaskNode.query.filter_by(id=node_id, task_id=task_id).first()
    if not node:
        return jsonify({'success': False, 'message': '节点不存在'}), 404

    # 删除子节点
    TaskNode.query.filter_by(parent_id=node_id).delete()
    db.session.delete(node)
    db.session.commit()

    task.update_progress()
    db.session.commit()

    cache.delete(f'user_tasks_{user_id}')

    return jsonify({'success': True, 'message': '节点删除成功'})
