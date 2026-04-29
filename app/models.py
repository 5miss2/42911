from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import UserMixin
from app import db, login_manager

user_roles = db.Table('user_roles',
    db.Column('user_id', db.Integer, db.ForeignKey('user.id'), primary_key=True),
    db.Column('role_id', db.Integer, db.ForeignKey('role.id'), primary_key=True)
)

route_lookouts = db.Table('route_lookouts',
    db.Column('route_id', db.Integer, db.ForeignKey('patrol_route.id'), primary_key=True),
    db.Column('lookout_id', db.Integer, db.ForeignKey('lookout_point.id'), primary_key=True)
)

class Role(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(20), unique=True, nullable=False)
    description = db.Column(db.String(100))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f'<Role {self.name}>'

class User(db.Model, UserMixin):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(64), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    real_name = db.Column(db.String(64))
    phone = db.Column(db.String(20))
    email = db.Column(db.String(120))
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    roles = db.relationship('Role', secondary=user_roles, backref=db.backref('users', lazy='dynamic'))

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def has_role(self, role_name):
        return any(role.name == role_name for role in self.roles)

    def is_admin(self):
        return self.has_role('admin')

    def is_patrol(self):
        return self.has_role('patrol') or self.has_role('admin')

    def __repr__(self):
        return f'<User {self.username}>'

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

class LookoutPoint(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    code = db.Column(db.String(20), unique=True, nullable=False)
    latitude = db.Column(db.Float)
    longitude = db.Column(db.Float)
    description = db.Column(db.Text)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    checkin_records = db.relationship('CheckinRecord', backref='lookout_point', lazy='dynamic')

    def __repr__(self):
        return f'<LookoutPoint {self.name}>'

class PatrolRoute(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    code = db.Column(db.String(20), unique=True, nullable=False)
    description = db.Column(db.Text)
    estimated_duration = db.Column(db.Integer)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    lookouts = db.relationship('LookoutPoint', secondary=route_lookouts, backref=db.backref('routes', lazy='dynamic'))
    checkin_records = db.relationship('CheckinRecord', backref='patrol_route', lazy='dynamic')

    def __repr__(self):
        return f'<PatrolRoute {self.name}>'

class CheckinRecord(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    lookout_id = db.Column(db.Integer, db.ForeignKey('lookout_point.id'), nullable=False)
    route_id = db.Column(db.Integer, db.ForeignKey('patrol_route.id'))
    checkin_time = db.Column(db.DateTime, default=datetime.utcnow)
    latitude = db.Column(db.Float)
    longitude = db.Column(db.Float)
    distance = db.Column(db.Float)
    photo_path = db.Column(db.String(255))
    remarks = db.Column(db.Text)
    is_valid = db.Column(db.Boolean, default=True)
    valid_reason = db.Column(db.String(255))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    user = db.relationship('User', backref='checkin_records')

    def __repr__(self):
        return f'<CheckinRecord {self.id}>'

    def get_valid_status(self):
        if self.is_valid:
            return ('success', '有效')
        else:
            return ('danger', '无效')

class FireReport(db.Model):
    STATUS_PENDING = 'pending'
    STATUS_CONFIRMED = 'confirmed'
    STATUS_PROCESSING = 'processing'
    STATUS_RESOLVED = 'resolved'
    STATUS_CLOSED = 'closed'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=False)
    latitude = db.Column(db.Float)
    longitude = db.Column(db.Float)
    location_name = db.Column(db.String(200))
    fire_level = db.Column(db.String(20))
    status = db.Column(db.String(20), default=STATUS_PENDING)
    photo_path = db.Column(db.String(255))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    user = db.relationship('User', backref='fire_reports')
    disposal_records = db.relationship('DisposalRecord', backref='fire_report', lazy='dynamic', order_by='DisposalRecord.created_at')

    def get_status_text(self):
        status_map = {
            self.STATUS_PENDING: '待处理',
            self.STATUS_CONFIRMED: '已确认',
            self.STATUS_PROCESSING: '处理中',
            self.STATUS_RESOLVED: '已解决',
            self.STATUS_CLOSED: '已关闭'
        }
        return status_map.get(self.status, self.status)

    def __repr__(self):
        return f'<FireReport {self.title}>'

class DisposalRecord(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    fire_report_id = db.Column(db.Integer, db.ForeignKey('fire_report.id'), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    action = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text)
    resources_used = db.Column(db.Text)
    result = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    user = db.relationship('User', backref='disposal_records')

    def __repr__(self):
        return f'<DisposalRecord {self.id}>'

class FireWarning(db.Model):
    LEVEL_LOW = 'low'
    LEVEL_MEDIUM = 'medium'
    LEVEL_HIGH = 'high'
    LEVEL_URGENT = 'urgent'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=False)
    level = db.Column(db.String(20), default=LEVEL_LOW)
    area = db.Column(db.String(200))
    latitude = db.Column(db.Float)
    longitude = db.Column(db.Float)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    user = db.relationship('User', backref='fire_warnings')

    def get_level_text(self):
        level_map = {
            self.LEVEL_LOW: '低风险',
            self.LEVEL_MEDIUM: '中风险',
            self.LEVEL_HIGH: '高风险',
            self.LEVEL_URGENT: '紧急'
        }
        return level_map.get(self.level, self.level)

    def get_level_class(self):
        class_map = {
            self.LEVEL_LOW: 'success',
            self.LEVEL_MEDIUM: 'warning',
            self.LEVEL_HIGH: 'danger',
            self.LEVEL_URGENT: 'dark'
        }
        return class_map.get(self.level, 'secondary')

    def __repr__(self):
        return f'<FireWarning {self.title}>'

class PatrolReport(db.Model):
    STATUS_DRAFT = 'draft'
    STATUS_SUBMITTED = 'submitted'
    STATUS_APPROVED = 'approved'
    STATUS_REJECTED = 'rejected'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    title = db.Column(db.String(200), nullable=False)
    content = db.Column(db.Text, nullable=False)
    route_id = db.Column(db.Integer, db.ForeignKey('patrol_route.id'))
    checkin_count = db.Column(db.Integer, default=0)
    issues_found = db.Column(db.Text)
    suggestions = db.Column(db.Text)
    status = db.Column(db.String(20), default=STATUS_DRAFT)
    reviewer_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    review_comments = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    user = db.relationship('User', backref='patrol_reports', foreign_keys=[user_id])
    reviewer = db.relationship('User', backref='reviewed_reports', foreign_keys=[reviewer_id])
    patrol_route = db.relationship('PatrolRoute', backref='reports')

    def get_status_text(self):
        status_map = {
            self.STATUS_DRAFT: '草稿',
            self.STATUS_SUBMITTED: '已提交',
            self.STATUS_APPROVED: '已审批',
            self.STATUS_REJECTED: '已驳回'
        }
        return status_map.get(self.status, self.status)

    def __repr__(self):
        return f'<PatrolReport {self.title}>'
