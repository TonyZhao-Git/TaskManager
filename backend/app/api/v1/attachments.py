import os
import uuid
from app.api.v1 import api_v1
from app.models.task import Task, TaskNode, Attachment
from app import db, cache
from flask import request, jsonify, current_app
from flask_jwt_extended import jwt_required, get_jwt_identity
from werkzeug.utils import secure_filename


ALLOWED_EXTENSIONS = {'txt', 'pdf', 'png', 'jpg', 'jpeg', 'gif', 'doc', 'docx', 'xls', 'xlsx', 'zip', 'rar'}


def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


# ========== 上传附件 ==========
@api_v1.route('/tasks/<int:task_id>/nodes/<int:node_id>/attachments', methods=['POST'])
@jwt_required()
def upload_attachment(task_id, node_id):
    user_id = int(get_jwt_identity())
    task = Task.query.filter_by(id=task_id, user_id=user_id).first()
    if not task:
        return jsonify({'success': False, 'message': '任务不存在'}), 404

    node = TaskNode.query.filter_by(id=node_id, task_id=task_id).first()
    if not node:
        return jsonify({'success': False, 'message': '节点不存在'}), 404

    if 'file' not in request.files:
        return jsonify({'success': False, 'message': '未找到文件'}), 400

    file = request.files['file']
    if file.filename == '':
        return jsonify({'success': False, 'message': '未选择文件'}), 400

    if not allowed_file(file.filename):
        return jsonify({'success': False, 'message': '不支持的文件类型'}), 400

    # 安全保存文件
    original_name = secure_filename(file.filename)
    ext = original_name.rsplit('.', 1)[1].lower() if '.' in original_name else ''
    unique_name = f'{uuid.uuid4().hex}.{ext}' if ext else uuid.uuid4().hex

    upload_dir = os.path.join(current_app.config['UPLOAD_FOLDER'], str(task_id), str(node_id))
    os.makedirs(upload_dir, exist_ok=True)
    file_path = os.path.join(upload_dir, unique_name)
    file.save(file_path)

    attachment = Attachment(
        filename=original_name,
        file_path=file_path,
        file_size=os.path.getsize(file_path),
        node_id=node_id
    )
    db.session.add(attachment)
    db.session.commit()

    return jsonify({
        'success': True,
        'message': '文件上传成功',
        'data': attachment.to_dict()
    }), 201


# ========== 获取节点附件列表 ==========
@api_v1.route('/tasks/<int:task_id>/nodes/<int:node_id>/attachments', methods=['GET'])
@jwt_required()
def get_attachments(task_id, node_id):
    user_id = int(get_jwt_identity())
    task = Task.query.filter_by(id=task_id, user_id=user_id).first()
    if not task:
        return jsonify({'success': False, 'message': '任务不存在'}), 404

    attachments = Attachment.query.filter_by(node_id=node_id).all()
    return jsonify({
        'success': True,
        'data': [a.to_dict() for a in attachments]
    })


# ========== 删除附件 ==========
@api_v1.route('/tasks/<int:task_id>/nodes/<int:node_id>/attachments/<int:attachment_id>', methods=['DELETE'])
@jwt_required()
def delete_attachment(task_id, node_id, attachment_id):
    user_id = int(get_jwt_identity())
    task = Task.query.filter_by(id=task_id, user_id=user_id).first()
    if not task:
        return jsonify({'success': False, 'message': '任务不存在'}), 404

    attachment = Attachment.query.filter_by(id=attachment_id, node_id=node_id).first()
    if not attachment:
        return jsonify({'success': False, 'message': '附件不存在'}), 404

    # 删除文件
    if os.path.exists(attachment.file_path):
        os.remove(attachment.file_path)

    db.session.delete(attachment)
    db.session.commit()

    return jsonify({'success': True, 'message': '附件删除成功'})
