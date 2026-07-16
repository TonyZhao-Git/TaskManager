from app.api.v1 import api_v1
from app.models.task import Task, TaskNode
from app.models.user import User
from app import db
from flask import request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from sqlalchemy import func, cast, Date
from datetime import datetime, timedelta


# ========== 每日任务完成统计 ==========
@api_v1.route('/stats/daily', methods=['GET'])
@jwt_required()
def daily_stats():
    user_id = int(get_jwt_identity())
    days = request.args.get('days', 30, type=int)
    end_date = datetime.utcnow()
    start_date = end_date - timedelta(days=days)

    # 按天统计完成的节点数
    daily_completed = (
        db.session.query(
            cast(TaskNode.completed_at, Date).label('date'),
            func.count(TaskNode.id).label('count')
        )
        .join(Task, TaskNode.task_id == Task.id)
        .filter(Task.user_id == user_id)
        .filter(TaskNode.completed == True)
        .filter(TaskNode.completed_at >= start_date)
        .group_by(cast(TaskNode.completed_at, Date))
        .order_by(cast(TaskNode.completed_at, Date))
        .all()
    )

    # 按天统计创建的任务数
    daily_created = (
        db.session.query(
            cast(Task.created_at, Date).label('date'),
            func.count(Task.id).label('count')
        )
        .filter(Task.user_id == user_id)
        .filter(Task.created_at >= start_date)
        .group_by(cast(Task.created_at, Date))
        .order_by(cast(Task.created_at, Date))
        .all()
    )

    # 生成日期范围内的完整数据
    date_range = []
    current = start_date
    while current <= end_date:
        date_range.append(current.strftime('%Y-%m-%d'))
        current += timedelta(days=1)

    completed_dict = {str(d.date): d.count for d in daily_completed}
    created_dict = {str(d.date): d.count for d in daily_created}

    result = []
    for date_str in date_range:
        result.append({
            'date': date_str,
            'completed': completed_dict.get(date_str, 0),
            'created': created_dict.get(date_str, 0)
        })

    return jsonify({
        'success': True,
        'data': result
    })


# ========== 任务概览统计 ==========
@api_v1.route('/stats/overview', methods=['GET'])
@jwt_required()
def overview_stats():
    user_id = int(get_jwt_identity())

    total_tasks = Task.query.filter_by(user_id=user_id).count()
    completed_tasks = Task.query.filter_by(user_id=user_id, status='completed').count()
    in_progress_tasks = Task.query.filter_by(user_id=user_id, status='in_progress').count()
    pending_tasks = Task.query.filter_by(user_id=user_id, status='pending').count()

    # 逾期任务
    overdue_tasks = Task.query.filter(
        Task.user_id == user_id,
        Task.end_date < datetime.utcnow(),
        Task.status.notin_(['completed', 'archived'])
    ).count()

    # 总工时
    total_hours = (
        db.session.query(func.coalesce(func.sum(TaskNode.work_hours), 0))
        .join(Task, TaskNode.task_id == Task.id)
        .filter(Task.user_id == user_id)
        .scalar()
    )

    # 各优先级任务数
    priority_stats = (
        db.session.query(Task.priority, func.count(Task.id))
        .filter(Task.user_id == user_id)
        .group_by(Task.priority)
        .all()
    )

    return jsonify({
        'success': True,
        'data': {
            'total_tasks': total_tasks,
            'completed_tasks': completed_tasks,
            'in_progress_tasks': in_progress_tasks,
            'pending_tasks': pending_tasks,
            'overdue_tasks': overdue_tasks,
            'total_work_hours': float(total_hours),
            'priority_stats': {p: c for p, c in priority_stats}
        }
    })


# ========== 周期趋势统计 ==========
@api_v1.route('/stats/trend', methods=['GET'])
@jwt_required()
def trend_stats():
    user_id = int(get_jwt_identity())
    period = request.args.get('period', 'week')  # week, month, quarter

    if period == 'week':
        days = 7
    elif period == 'month':
        days = 30
    elif period == 'quarter':
        days = 90
    else:
        days = 7

    start_date = datetime.utcnow() - timedelta(days=days)

    # 按天统计完成节点数和工时
    daily_data = (
        db.session.query(
            cast(TaskNode.completed_at, Date).label('date'),
            func.count(TaskNode.id).label('completed_count'),
            func.coalesce(func.sum(TaskNode.work_hours), 0).label('work_hours')
        )
        .join(Task, TaskNode.task_id == Task.id)
        .filter(Task.user_id == user_id)
        .filter(TaskNode.completed == True)
        .filter(TaskNode.completed_at >= start_date)
        .group_by(cast(TaskNode.completed_at, Date))
        .order_by(cast(TaskNode.completed_at, Date))
        .all()
    )

    date_range = []
    current = start_date
    while current <= datetime.utcnow():
        date_range.append(current.strftime('%Y-%m-%d'))
        current += timedelta(days=1)

    data_dict = {str(d.date): {'completed': d.completed_count, 'hours': float(d.work_hours)} for d in daily_data}

    result = []
    for date_str in date_range:
        d = data_dict.get(date_str, {'completed': 0, 'hours': 0})
        result.append({
            'date': date_str,
            'completed': d['completed'],
            'work_hours': d['hours']
        })

    return jsonify({
        'success': True,
        'data': result
    })
