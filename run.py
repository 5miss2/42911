from app import create_app, db
from app.models import User, Role

app = create_app()

@app.shell_context_processor
def make_shell_context():
    return {'db': db, 'User': User, 'Role': Role}

def create_admin():
    with app.app_context():
        admin_role = Role.query.filter_by(name='admin').first()
        if not admin_role:
            admin_role = Role(name='admin', description='系统管理员')
            db.session.add(admin_role)
            db.session.commit()
        
        admin_user = User.query.filter_by(username='admin').first()
        if not admin_user:
            admin_user = User(
                username='admin',
                real_name='系统管理员',
                is_active=True
            )
            admin_user.set_password('admin123')
            admin_user.roles.append(admin_role)
            db.session.add(admin_user)
            db.session.commit()
            print('管理员账户已创建:')
            print('用户名: admin')
            print('密码: admin123')
        else:
            print('管理员账户已存在')

if __name__ == '__main__':
    create_admin()
    app.run(debug=True, host='0.0.0.0', port=5000)
