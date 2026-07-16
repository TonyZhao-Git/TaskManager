from app import create_app, db
from app.models import User, Role, Task, TaskNode, Attachment

app = create_app()


@app.shell_context_processor
def make_shell_context():
    return {
        'db': db,
        'User': User,
        'Role': Role,
        'Task': Task,
        'TaskNode': TaskNode,
        'Attachment': Attachment
    }


@app.cli.command()
def init_db():
    """初始化数据库"""
    db.create_all()
    # 创建默认角色
    if not Role.query.filter_by(name='admin').first():
        admin_role = Role(name='admin', description='管理员')
        db.session.add(admin_role)
    if not Role.query.filter_by(name='user').first():
        user_role = Role(name='user', description='普通用户')
        db.session.add(user_role)
    db.session.commit()
    print('数据库初始化完成')


@app.cli.command()
def create_admin():
    """创建管理员账户"""
    import getpass
    username = input('用户名: ')
    email = input('邮箱: ')
    password = getpass.getpass('密码: ')

    admin_role = Role.query.filter_by(name='admin').first()
    if not admin_role:
        admin_role = Role(name='admin', description='管理员')
        db.session.add(admin_role)
        db.session.commit()

    user = User(username=username, email=email)
    user.set_password(password)
    user.roles.append(admin_role)
    user.email_verified = True
    db.session.add(user)
    db.session.commit()
    print(f'管理员 {username} 创建成功')


if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
