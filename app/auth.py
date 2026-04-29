from flask import render_template, redirect, url_for, flash, request
from flask_login import login_user, logout_user, login_required, current_user
from functools import wraps
from app import db
from app.auth import auth
from app.models import User, Role
from app.forms import LoginForm, RegistrationForm, UserForm

def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated or not current_user.is_admin():
            flash('您没有权限访问此页面', 'danger')
            return redirect(url_for('main.index'))
        return f(*args, **kwargs)
    return decorated_function

@auth.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('main.index'))
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(username=form.username.data).first()
        if user is None or not user.check_password(form.password.data):
            flash('用户名或密码错误', 'danger')
            return redirect(url_for('auth.login'))
        if not user.is_active:
            flash('您的账户已被禁用', 'danger')
            return redirect(url_for('auth.login'))
        login_user(user, remember=form.remember_me.data)
        flash(f'欢迎回来，{user.real_name or user.username}！', 'success')
        next_page = request.args.get('next')
        return redirect(next_page or url_for('main.index'))
    return render_template('auth/login.html', form=form, title='登录')

@auth.route('/logout')
@login_required
def logout():
    logout_user()
    flash('您已成功退出登录', 'info')
    return redirect(url_for('auth.login'))

@auth.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('main.index'))
    form = RegistrationForm()
    if form.validate_on_submit():
        existing_user = User.query.filter_by(username=form.username.data).first()
        if existing_user:
            flash('用户名已存在，请选择其他用户名', 'danger')
            return redirect(url_for('auth.register'))
        user = User(
            username=form.username.data,
            real_name=form.real_name.data,
            phone=form.phone.data,
            email=form.email.data
        )
        user.set_password(form.password.data)
        viewer_role = Role.query.filter_by(name='viewer').first()
        if viewer_role:
            user.roles.append(viewer_role)
        db.session.add(user)
        db.session.commit()
        flash('注册成功！请登录', 'success')
        return redirect(url_for('auth.login'))
    return render_template('auth/register.html', form=form, title='注册')

@auth.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    form = UserForm(obj=current_user)
    if form.validate_on_submit():
        form.populate_obj(current_user)
        db.session.commit()
        flash('个人信息已更新', 'success')
        return redirect(url_for('auth.profile'))
    return render_template('auth/profile.html', form=form, title='个人信息')

@auth.route('/users')
@login_required
@admin_required
def user_list():
    users = User.query.order_by(User.created_at.desc()).all()
    return render_template('auth/user_list.html', users=users, title='用户管理')

@auth.route('/user/<int:user_id>/edit', methods=['GET', 'POST'])
@login_required
@admin_required
def user_edit(user_id):
    user = User.query.get_or_404(user_id)
    form = UserForm(obj=user)
    if form.validate_on_submit():
        form.populate_obj(user)
        db.session.commit()
        flash('用户信息已更新', 'success')
        return redirect(url_for('auth.user_list'))
    return render_template('auth/user_form.html', form=form, user=user, title='编辑用户')

@auth.route('/user/<int:user_id>/roles', methods=['GET', 'POST'])
@login_required
@admin_required
def user_roles(user_id):
    user = User.query.get_or_404(user_id)
    all_roles = Role.query.all()
    if request.method == 'POST':
        selected_role_ids = request.form.getlist('roles')
        user.roles = [Role.query.get(int(rid)) for rid in selected_role_ids]
        db.session.commit()
        flash('用户角色已更新', 'success')
        return redirect(url_for('auth.user_list'))
    user_role_ids = [role.id for role in user.roles]
    return render_template('auth/user_roles.html', user=user, all_roles=all_roles, user_role_ids=user_role_ids, title='分配角色')

@auth.route('/user/<int:user_id>/reset_password', methods=['POST'])
@login_required
@admin_required
def reset_password(user_id):
    user = User.query.get_or_404(user_id)
    default_password = '123456'
    user.set_password(default_password)
    db.session.commit()
    flash(f'密码已重置为: {default_password}', 'success')
    return redirect(url_for('auth.user_list'))

@auth.route('/change_password', methods=['GET', 'POST'])
@login_required
def change_password():
    if request.method == 'POST':
        old_password = request.form.get('old_password')
        new_password = request.form.get('new_password')
        confirm_password = request.form.get('confirm_password')
        if not current_user.check_password(old_password):
            flash('原密码错误', 'danger')
            return redirect(url_for('auth.change_password'))
        if new_password != confirm_password:
            flash('两次输入的新密码不一致', 'danger')
            return redirect(url_for('auth.change_password'))
        if len(new_password) < 6:
            flash('新密码长度至少为6位', 'danger')
            return redirect(url_for('auth.change_password'))
        current_user.set_password(new_password)
        db.session.commit()
        flash('密码修改成功，请重新登录', 'success')
        logout_user()
        return redirect(url_for('auth.login'))
    return render_template('auth/change_password.html', title='修改密码')
