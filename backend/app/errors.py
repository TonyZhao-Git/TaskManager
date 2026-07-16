from flask import jsonify
from werkzeug.exceptions import HTTPException


def register_error_handlers(app):
    @app.errorhandler(HTTPException)
    def handle_http_error(e):
        return jsonify({
            'success': False,
            'message': e.description,
            'error_code': e.code
        }), e.code

    @app.errorhandler(Exception)
    def handle_generic_error(e):
        return jsonify({
            'success': False,
            'message': '服务器内部错误',
            'error_code': 500
        }), 500
