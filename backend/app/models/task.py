from app import db
from datetime import datetime


class Task(db.Model):
    __tablename__ = 'tasks'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, default='')
    status = db.Column(db.String(20), default='pending')  # pending, in_progress, completed, archived
    priority = db.Column(db.String(20), default='medium')  # low, medium, high, urgent
    progress = db.Column(db.Float, default=0.0)
    start_date = db.Column(db.DateTime)
    end_date = db.Column(db.DateTime)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    user = db.relationship('User', backref=db.backref('tasks', lazy='dynamic'))
    nodes = db.relationship('TaskNode', backref='task', lazy='dynamic',
                            order_by='TaskNode.order')

    def update_progress(self):
        """基于小节点的完成度自动计算总任务进度"""
        # 只统计叶子节点（没有子节点的节点）
        all_nodes = TaskNode.query.filter_by(task_id=self.id).all()
        if not all_nodes:
            self.progress = 0.0
            return

        # 找出叶子节点
        parent_ids = {n.parent_id for n in all_nodes if n.parent_id}
        leaf_nodes = [n for n in all_nodes if n.id not in parent_ids]

        if not leaf_nodes:
            leaf_nodes = all_nodes

        completed = sum(1 for n in leaf_nodes if n.completed)
        self.progress = round((completed / len(leaf_nodes)) * 100, 1)

        # 自动更新状态
        if self.progress == 100:
            self.status = 'completed'
        elif self.progress > 0:
            if self.status == 'pending':
                self.status = 'in_progress'

    def to_dict(self, include_nodes=False):
        data = {
            'id': self.id,
            'name': self.name,
            'description': self.description,
            'status': self.status,
            'priority': self.priority,
            'progress': self.progress,
            'start_date': self.start_date.isoformat() if self.start_date else None,
            'end_date': self.end_date.isoformat() if self.end_date else None,
            'user_id': self.user_id,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
            'nodes_count': self.nodes.count()
        }
        if include_nodes:
            root_nodes = TaskNode.query.filter_by(
                task_id=self.id, parent_id=None
            ).order_by(TaskNode.order).all()
            data['nodes'] = [n.to_dict(include_children=True) for n in root_nodes]
        return data


class TaskNode(db.Model):
    __tablename__ = 'task_nodes'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, default='')
    content = db.Column(db.Text, default='')  # 富文本内容
    completed = db.Column(db.Boolean, default=False)
    completed_at = db.Column(db.DateTime)
    planned_date = db.Column(db.DateTime)  # 计划完成时间
    work_hours = db.Column(db.Float, default=0)  # 工时
    order = db.Column(db.Integer, default=0)
    task_id = db.Column(db.Integer, db.ForeignKey('tasks.id'), nullable=False, index=True)
    parent_id = db.Column(db.Integer, db.ForeignKey('task_nodes.id'), index=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    parent = db.relationship('TaskNode', remote_side=[id],
                             backref=db.backref('children', lazy='dynamic'))
    attachments = db.relationship('Attachment', backref='node', lazy='dynamic',
                                  cascade='all, delete-orphan')

    def to_dict(self, include_children=False):
        data = {
            'id': self.id,
            'name': self.name,
            'description': self.description,
            'content': self.content,
            'completed': self.completed,
            'completed_at': self.completed_at.isoformat() if self.completed_at else None,
            'planned_date': self.planned_date.isoformat() if self.planned_date else None,
            'work_hours': self.work_hours,
            'order': self.order,
            'task_id': self.task_id,
            'parent_id': self.parent_id,
            'attachments': [a.to_dict() for a in self.attachments],
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
        }
        if include_children:
            data['children'] = [c.to_dict(include_children=True)
                                for c in self.children.order_by(TaskNode.order)]
        return data


class Attachment(db.Model):
    __tablename__ = 'attachments'

    id = db.Column(db.Integer, primary_key=True)
    filename = db.Column(db.String(255), nullable=False)
    file_path = db.Column(db.String(500), nullable=False)
    file_size = db.Column(db.Integer, default=0)
    node_id = db.Column(db.Integer, db.ForeignKey('task_nodes.id'), nullable=False, index=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id,
            'filename': self.filename,
            'file_size': self.file_size,
            'node_id': self.node_id,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }
