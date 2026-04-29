from flask import render_template, redirect, url_for, flash, request
from flask_login import login_required
from app import db
from app.patrol import patrol
from app.models import PatrolRoute, LookoutPoint, CheckinRecord
from app.forms import PatrolRouteForm
from app.auth import admin_required

@patrol.route('/')
@login_required
def list():
    page = request.args.get('page', 1, type=int)
    per_page = 10
    pagination = PatrolRoute.query.order_by(PatrolRoute.created_at.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    routes = pagination.items
    return render_template('patrol/list.html', 
                         routes=routes, 
                         pagination=pagination,
                         title='巡查路线管理')

@patrol.route('/add', methods=['GET', 'POST'])
@login_required
@admin_required
def add():
    form = PatrolRouteForm()
    if form.validate_on_submit():
        existing = PatrolRoute.query.filter_by(code=form.code.data).first()
        if existing:
            flash('路线编号已存在', 'danger')
            return redirect(url_for('patrol.add'))
        route = PatrolRoute(
            name=form.name.data,
            code=form.code.data,
            description=form.description.data,
            estimated_duration=form.estimated_duration.data,
            is_active=form.is_active.data
        )
        db.session.add(route)
        db.session.commit()
        flash('巡查路线添加成功', 'success')
        return redirect(url_for('patrol.list'))
    return render_template('patrol/form.html', form=form, title='添加巡查路线')

@patrol.route('/<int:route_id>')
@login_required
def detail(route_id):
    route = PatrolRoute.query.get_or_404(route_id)
    lookouts = route.lookouts
    recent_checkins = route.checkin_records.order_by(CheckinRecord.checkin_time.desc()).limit(10).all()
    return render_template('patrol/detail.html', 
                         route=route,
                         lookouts=lookouts,
                         recent_checkins=recent_checkins,
                         title='巡查路线详情')

@patrol.route('/<int:route_id>/edit', methods=['GET', 'POST'])
@login_required
@admin_required
def edit(route_id):
    route = PatrolRoute.query.get_or_404(route_id)
    form = PatrolRouteForm(obj=route)
    if form.validate_on_submit():
        if form.code.data != route.code:
            existing = PatrolRoute.query.filter_by(code=form.code.data).first()
            if existing:
                flash('路线编号已存在', 'danger')
                return redirect(url_for('patrol.edit', route_id=route_id))
        form.populate_obj(route)
        db.session.commit()
        flash('巡查路线信息已更新', 'success')
        return redirect(url_for('patrol.detail', route_id=route_id))
    return render_template('patrol/form.html', form=form, route=route, title='编辑巡查路线')

@patrol.route('/<int:route_id>/delete', methods=['POST'])
@login_required
@admin_required
def delete(route_id):
    route = PatrolRoute.query.get_or_404(route_id)
    if route.checkin_records.count() > 0:
        flash('该巡查路线有关联的打卡记录，无法删除', 'danger')
        return redirect(url_for('patrol.list'))
    db.session.delete(route)
    db.session.commit()
    flash('巡查路线已删除', 'success')
    return redirect(url_for('patrol.list'))

@patrol.route('/<int:route_id>/lookouts', methods=['GET', 'POST'])
@login_required
@admin_required
def manage_lookouts(route_id):
    route = PatrolRoute.query.get_or_404(route_id)
    all_lookouts = LookoutPoint.query.filter_by(is_active=True).all()
    
    if request.method == 'POST':
        selected_lookout_ids = request.form.getlist('lookouts')
        route.lookouts = [LookoutPoint.query.get(int(lid)) for lid in selected_lookout_ids]
        db.session.commit()
        flash('路线瞭望点已更新', 'success')
        return redirect(url_for('patrol.detail', route_id=route_id))
    
    route_lookout_ids = [lookout.id for lookout in route.lookouts]
    return render_template('patrol/manage_lookouts.html', 
                         route=route,
                         all_lookouts=all_lookouts,
                         route_lookout_ids=route_lookout_ids,
                         title='管理路线瞭望点')

@patrol.route('/<int:route_id>/toggle', methods=['POST'])
@login_required
@admin_required
def toggle(route_id):
    route = PatrolRoute.query.get_or_404(route_id)
    route.is_active = not route.is_active
    db.session.commit()
    status = '激活' if route.is_active else '停用'
    flash(f'巡查路线已{status}', 'success')
    return redirect(url_for('patrol.list'))
