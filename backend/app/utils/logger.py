import json
from functools import wraps
from flask import request
from flask_jwt_extended import get_jwt_identity
from app.models.user import User
from app.models.log import OperationLog
from app import db
from app.utils.auth import get_client_ip


def log_operation(action, module):
    """操作日志装饰器"""
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            user_id = None
            username = 'anonymous'
            target_id = kwargs.get('task_id') or kwargs.get('node_id') or kwargs.get('attachment_id')
            target_name = ''
            
            # 获取用户信息
            try:
                user_id = int(get_jwt_identity())
                user = User.query.get(user_id)
                if user:
                    username = user.username
            except Exception:
                pass

            # 获取请求数据
            request_data = None
            if request.method in ['POST', 'PUT', 'DELETE']:
                try:
                    request_data = json.dumps(request.get_json(silent=True) or {})
                except Exception:
                    pass

            # 执行原函数
            try:
                result = fn(*args, **kwargs)

                # 解析 Flask 响应：可能是 (Response, status_code) 或 Response
                response_obj = result[0] if isinstance(result, tuple) else result
                status_code = result[1] if isinstance(result, tuple) and len(result) > 1 else None

                response_data = None
                if response_obj and hasattr(response_obj, 'get_data'):
                    try:
                        raw = response_obj.get_data(as_text=True)
                        import json as _json
                        resp_dict = _json.loads(raw) if raw else {}
                        response_data = raw[:2000]
                        # 从响应中提取目标名称
                        if isinstance(resp_dict, dict) and 'data' in resp_dict and isinstance(resp_dict['data'], dict):
                            target_name = resp_dict['data'].get('name', '')[:200]
                    except Exception:
                        pass

                # 记录成功日志
                log = OperationLog(
                    user_id=user_id,
                    username=username,
                    action=action,
                    module=module,
                    target_id=target_id,
                    target_name=target_name,
                    ip_address=get_client_ip(),
                    user_agent=request.headers.get('User-Agent', '')[:500],
                    request_data=request_data,
                    response_data=response_data,
                    success=True
                )
                db.session.add(log)
                db.session.commit()

                return result
            except Exception as e:
                # 记录失败日志
                log = OperationLog(
                    user_id=user_id,
                    username=username,
                    action=action,
                    module=module,
                    target_id=target_id,
                    ip_address=get_client_ip(),
                    user_agent=request.headers.get('User-Agent', '')[:500],
                    request_data=request_data,
                    success=False,
                    error_message=str(e)[:1000]
                )
                db.session.add(log)
                db.session.commit()
                raise

        return wrapper
    return decorator
