from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, BooleanField, SubmitField, TextAreaField, SelectField, FloatField, IntegerField, DateTimeField, FileField
from wtforms.validators import DataRequired, Length, Email, EqualTo, Optional
from flask_wtf.file import FileAllowed

class LoginForm(FlaskForm):
    username = StringField('用户名', validators=[DataRequired(), Length(1, 64)])
    password = PasswordField('密码', validators=[DataRequired()])
    remember_me = BooleanField('记住我')
    submit = SubmitField('登录')

class RegistrationForm(FlaskForm):
    username = StringField('用户名', validators=[DataRequired(), Length(1, 64)])
    password = PasswordField('密码', validators=[DataRequired()])
    password2 = PasswordField('重复密码', validators=[DataRequired(), EqualTo('password')])
    real_name = StringField('真实姓名', validators=[Length(0, 64)])
    phone = StringField('电话', validators=[Length(0, 20)])
    email = StringField('邮箱', validators=[Optional(), Email()])
    submit = SubmitField('注册')

class UserForm(FlaskForm):
    username = StringField('用户名', validators=[DataRequired(), Length(1, 64)])
    real_name = StringField('真实姓名', validators=[Length(0, 64)])
    phone = StringField('电话', validators=[Length(0, 20)])
    email = StringField('邮箱', validators=[Optional(), Email()])
    is_active = BooleanField('是否激活')
    submit = SubmitField('保存')

class LookoutPointForm(FlaskForm):
    name = StringField('瞭望点名称', validators=[DataRequired(), Length(1, 100)])
    code = StringField('瞭望点编号', validators=[DataRequired(), Length(1, 20)])
    latitude = FloatField('纬度', validators=[Optional()])
    longitude = FloatField('经度', validators=[Optional()])
    description = TextAreaField('描述', validators=[Optional()])
    is_active = BooleanField('是否激活', default=True)
    submit = SubmitField('保存')

class PatrolRouteForm(FlaskForm):
    name = StringField('路线名称', validators=[DataRequired(), Length(1, 100)])
    code = StringField('路线编号', validators=[DataRequired(), Length(1, 20)])
    description = TextAreaField('描述', validators=[Optional()])
    estimated_duration = IntegerField('预计时长（分钟）', validators=[Optional()])
    is_active = BooleanField('是否激活', default=True)
    submit = SubmitField('保存')

class CheckinForm(FlaskForm):
    lookout_id = SelectField('瞭望点', coerce=int, validators=[DataRequired()])
    route_id = SelectField('巡查路线', coerce=int, validators=[Optional()])
    latitude = FloatField('当前纬度', validators=[Optional()])
    longitude = FloatField('当前经度', validators=[Optional()])
    photo = FileField('现场照片', validators=[Optional(), FileAllowed(['jpg', 'png', 'jpeg', 'gif'], '只允许上传图片文件')])
    remarks = TextAreaField('备注', validators=[Optional()])
    submit = SubmitField('打卡')

class RouteCheckinForm(FlaskForm):
    route_id = SelectField('选择巡查路线', coerce=int, validators=[DataRequired()])
    submit = SubmitField('开始路线打卡')

class FireReportForm(FlaskForm):
    title = StringField('火情标题', validators=[DataRequired(), Length(1, 200)])
    description = TextAreaField('火情描述', validators=[DataRequired()])
    latitude = FloatField('纬度', validators=[Optional()])
    longitude = FloatField('经度', validators=[Optional()])
    location_name = StringField('地点名称', validators=[Optional(), Length(0, 200)])
    fire_level = SelectField('火情级别', choices=[
        ('', '请选择级别'),
        ('level1', '一级火情（轻微）'),
        ('level2', '二级火情（一般）'),
        ('level3', '三级火情（严重）'),
        ('level4', '四级火情（特别严重）')
    ], validators=[Optional()])
    photo = FileField('现场照片', validators=[Optional(), FileAllowed(['jpg', 'png', 'jpeg', 'gif'], '只允许上传图片文件')])
    submit = SubmitField('提交火情')

class DisposalForm(FlaskForm):
    action = StringField('处置行动', validators=[DataRequired(), Length(1, 100)])
    description = TextAreaField('详细描述', validators=[Optional()])
    resources_used = TextAreaField('使用资源', validators=[Optional()])
    result = TextAreaField('处置结果', validators=[Optional()])
    submit = SubmitField('记录处置')

class FireWarningForm(FlaskForm):
    title = StringField('预警标题', validators=[DataRequired(), Length(1, 200)])
    description = TextAreaField('预警描述', validators=[DataRequired()])
    level = SelectField('预警级别', choices=[
        ('low', '低风险'),
        ('medium', '中风险'),
        ('high', '高风险'),
        ('urgent', '紧急')
    ], validators=[DataRequired()], default='low')
    area = StringField('影响区域', validators=[Optional(), Length(0, 200)])
    latitude = FloatField('纬度', validators=[Optional()])
    longitude = FloatField('经度', validators=[Optional()])
    submit = SubmitField('发布预警')

class PatrolReportForm(FlaskForm):
    title = StringField('报告标题', validators=[DataRequired(), Length(1, 200)])
    content = TextAreaField('报告内容', validators=[DataRequired()])
    route_id = SelectField('巡查路线', coerce=int, validators=[Optional()])
    checkin_count = IntegerField('打卡次数', validators=[Optional()], default=0)
    issues_found = TextAreaField('发现问题', validators=[Optional()])
    suggestions = TextAreaField('建议', validators=[Optional()])
    submit = SubmitField('保存草稿')
    submit_and_submit = SubmitField('提交审核')
