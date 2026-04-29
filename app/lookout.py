from flask import render_template, redirect, url_for, flash, request
from flask_login import login_required
from app import db
from app.lookout import lookout
from app.models import LookoutPoint, PatrolRoute, CheckinRecord
from app.forms import LookoutPointForm
from app.auth import admin_required

@lookout.route('/')
@login_required
def list():
    page = request.args.get('page', 1, type=int)
    per_page = 10
    pagination = LookoutPoint.query.order_by(LookoutPoint.created_at.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    lookouts = pagination.items
    return render_template('lookout/list.html', 
                         lookouts=lookouts, 
                         pagination=pagination,
                         title='瞭望点管理')

@lookout.route('/add', methods=['GET', 'POST'])
@login_required
@admin_required
def add():
    form = LookoutPointForm()
    if form.validate_on_submit():
        existing = LookoutPoint.query.filter_by(code=form.code.data).first()
        if existing:
            flash('瞭望点编号已存在', 'danger')
            return redirect(url_for('lookout.add'))
        lookout = LookoutPoint(
            name=form.name.data,
            code=form.code.data,
            latitude=form.latitude.data,
            longitude=form.longitude.data,
            description=form.description.data,
            is_active=form.is_active.data
        )
        db.session.add(lookout)
        db.session.commit()
        flash('瞭望点添加成功', 'success')
        return redirect(url_for('lookout.list'))
    return render_template('lookout/form.html', form=form, title='添加瞭望点')

@lookout.route('/<int:lookout_id>')
@login_required
def detail(lookout_id):
    lookout = LookoutPoint.query.get_or_404(lookout_id)
    recent_checkins = lookout.checkin_records.order_by(CheckinRecord.checkin_time.desc()).limit(10).all()
    return render_template('lookout/detail.html', 
                         lookout=lookout,
                         recent_checkins=recent_checkins,
                         title='瞭望点详情')

@lookout.route('/<int:lookout_id>/edit', methods=['GET', 'POST'])
@login_required
@admin_required
def edit(lookout_id):
    lookout = LookoutPoint.query.get_or_404(lookout_id)
    form = LookoutPointForm(obj=lookout)
    if form.validate_on_submit():
        if form.code.data != lookout.code:
            existing = LookoutPoint.query.filter_by(code=form.code.data).first()
            if existing:
                flash('瞭望点编号已存在', 'danger')
                return redirect(url_for('lookout.edit', lookout_id=lookout_id))
        form.populate_obj(lookout)
        db.session.commit()
        flash('瞭望点信息已更新', 'success')
        return redirect(url_for('lookout.detail', lookout_id=lookout_id))
    return render_template('lookout/form.html', form=form, lookout=lookout, title='编辑瞭望点')

@lookout.route('/<int:lookout_id>/delete', methods=['POST'])
@login_required
@admin_required
def delete(lookout_id):
    lookout = LookoutPoint.query.get_or_404(lookout_id)
    if lookout.checkin_records.count() > 0:
        flash('该瞭望点有关联的打卡记录，无法删除', 'danger')
        return redirect(url_for('lookout.list'))
    db.session.delete(lookout)
    db.session.commit()
    flash('瞭望点已删除', 'success')
    return redirect(url_for('lookout.list'))

@lookout.route('/<int:lookout_id>/toggle', methods=['POST'])
@login_required
@admin_required
def toggle(lookout_id):
    lookout = LookoutPoint.query.get_or_404(lookout_id)
    lookout.is_active = not lookout.is_active
    db.session.commit()
    status = '激活' if lookout.is_active else '停用'
    flash(f'瞭望点已{status}', 'success')
    return redirect(url_for('lookout.list'))
