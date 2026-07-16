from app import db
from datetime import datetime


class OperationLog(db.Model):
    """操作日志模型"""
    __tablename__ = 'operation_logs'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    username = db.Column(db.String(50), nullable=False)
    action = db.Column(db.String(50), nullable=False)  # create, update, delete, query
    module = db.Column(db.String(50), nullable=False)  # tasks, nodes, attachments, users
    target_id = db.Column(db.Integer)  # 操作目标ID
    target_name = db.Column(db.String(200))  # 操作目标名称
    ip_address = db.Column(db.String(50))
    user_agent = db.Column(db.String(500))
    request_data = db.Column(db.Text)  # 请求数据（JSON格式）
    response_data = db.Column(db.Text)  # 响应数据（JSON格式）
    success = db.Column(db.Boolean, default=True)
    error_message = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'username': self.username,
            'action': self.action,
            'module': self.module,
            'target_id': self.target_id,
            'target_name': self.target_name,
            'ip_address': self.ip_address,
            'user_agent': self.user_agent,
            'request_data': self.request_data,
            'response_data': self.response_data,
            'success': self.success,
            'error_message': self.error_message,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }
