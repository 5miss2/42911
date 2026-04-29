from flask import render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from app import db
from app.warning import warning
from app.models import FireWarning
from app.forms import FireWarningForm
from app.auth import admin_required

@warning.route('/')
@login_required
def list():
    page = request.args.get('page', 1, type=int)
    per_page = 10
    level_filter = request.args.get('level', '')
    
    query = FireWarning.query
    if level_filter:
        query = query.filter_by(level=level_filter)
    
    pagination = query.order_by(FireWarning.created_at.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    warnings = pagination.items
    
    levels = [
        ('', '全部级别'),
        ('low', '低风险'),
        ('medium', '中风险'),
        ('high', '高风险'),
        ('urgent', '紧急')
    ]
    
    return render_template('warning/list.html', 
                         warnings=warnings, 
                         pagination=pagination,
                         level_filter=level_filter,
                         levels=levels,
                         title='火险预警')

@warning.route('/add', methods=['GET', 'POST'])
@login_required
@admin_required
def add():
    form = FireWarningForm()
    if form.validate_on_submit():
        warning = FireWarning(
            user_id=current_user.id,
            title=form.title.data,
            description=form.description.data,
            level=form.level.data,
            area=form.area.data,
            latitude=form.latitude.data,
            longitude=form.longitude.data,
            is_active=True
        )
        db.session.add(warning)
        db.session.commit()
        flash('火险预警发布成功', 'success')
        return redirect(url_for('warning.list'))
    return render_template('warning/form.html', form=form, title='发布预警')

@warning.route('/<int:warning_id>')
@login_required
def detail(warning_id):
    warning = FireWarning.query.get_or_404(warning_id)
    return render_template('warning/detail.html', 
                         warning=warning,
                         title='预警详情')

@warning.route('/<int:warning_id>/edit', methods=['GET', 'POST'])
@login_required
@admin_required
def edit(warning_id):
    warning = FireWarning.query.get_or_404(warning_id)
    form = FireWarningForm(obj=warning)
    if form.validate_on_submit():
        form.populate_obj(warning)
        db.session.commit()
        flash('预警信息已更新', 'success')
        return redirect(url_for('warning.detail', warning_id=warning_id))
    return render_template('warning/form.html', form=form, warning=warning, title='编辑预警')

@warning.route('/<int:warning_id>/toggle', methods=['POST'])
@login_required
@admin_required
def toggle(warning_id):
    warning = FireWarning.query.get_or_404(warning_id)
    warning.is_active = not warning.is_active
    db.session.commit()
    status = '激活' if warning.is_active else '解除'
    flash(f'预警已{status}', 'success')
    return redirect(url_for('warning.list'))

@warning.route('/<int:warning_id>/delete', methods=['POST'])
@login_required
@admin_required
def delete(warning_id):
    warning = FireWarning.query.get_or_404(warning_id)
    db.session.delete(warning)
    db.session.commit()
    flash('预警已删除', 'success')
    return redirect(url_for('warning.list'))

@warning.route('/active')
@login_required
def active():
    page = request.args.get('page', 1, type=int)
    per_page = 10
    pagination = FireWarning.query.filter_by(is_active=True).order_by(
        FireWarning.created_at.desc()
    ).paginate(page=page, per_page=per_page, error_out=False)
    warnings = pagination.items
    return render_template('warning/active.html', 
                         warnings=warnings,
                         pagination=pagination,
                         title='活动预警')
