from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from config import Config

db = SQLAlchemy()
login_manager = LoginManager()
login_manager.login_view = 'auth.login'
login_manager.login_message = '请先登录以访问此页面'

def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    db.init_app(app)
    login_manager.init_app(app)

    from app.auth import auth as auth_blueprint
    app.register_blueprint(auth_blueprint, url_prefix='/auth')

    from app.main import main as main_blueprint
    app.register_blueprint(main_blueprint)

    from app.lookout import lookout as lookout_blueprint
    app.register_blueprint(lookout_blueprint, url_prefix='/lookout')

    from app.patrol import patrol as patrol_blueprint
    app.register_blueprint(patrol_blueprint, url_prefix='/patrol')

    from app.checkin import checkin as checkin_blueprint
    app.register_blueprint(checkin_blueprint, url_prefix='/checkin')

    from app.fire import fire as fire_blueprint
    app.register_blueprint(fire_blueprint, url_prefix='/fire')

    from app.warning import warning as warning_blueprint
    app.register_blueprint(warning_blueprint, url_prefix='/warning')

    from app.report import report as report_blueprint
    app.register_blueprint(report_blueprint, url_prefix='/report')

    with app.app_context():
        db.create_all()
        from app.models import Role
        roles = Role.query.all()
        if not roles:
            admin_role = Role(name='admin', description='系统管理员，拥有所有权限')
            patrol_role = Role(name='patrol', description='巡查员，负责巡查和打卡')
            viewer_role = Role(name='viewer', description='查看者，只能查看数据')
            db.session.add_all([admin_role, patrol_role, viewer_role])
            db.session.commit()

    return app
