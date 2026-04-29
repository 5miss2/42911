import os
from flask import render_template, redirect, url_for, flash, request, current_app
from flask_login import login_required, current_user
from werkzeug.utils import secure_filename
from app import db
from app.fire import fire
from app.models import FireReport, DisposalRecord
from app.forms import FireReportForm, DisposalForm
from app.auth import admin_required
from datetime import datetime

def allowed_file(filename):
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in current_app.config['ALLOWED_EXTENSIONS']

@fire.route('/')
@login_required
def list():
    page = request.args.get('page', 1, type=int)
    per_page = 10
    status_filter = request.args.get('status', '')
    
    query = FireReport.query
    if status_filter:
        query = query.filter_by(status=status_filter)
    
    pagination = query.order_by(FireReport.created_at.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    reports = pagination.items
    
    statuses = [
        ('', '全部状态'),
        (FireReport.STATUS_PENDING, '待处理'),
        (FireReport.STATUS_CONFIRMED, '已确认'),
        (FireReport.STATUS_PROCESSING, '处理中'),
        (FireReport.STATUS_RESOLVED, '已解决'),
        (FireReport.STATUS_CLOSED, '已关闭')
    ]
    
    return render_template('fire/list.html', 
                         reports=reports, 
                         pagination=pagination,
                         status_filter=status_filter,
                         statuses=statuses,
                         title='火情管理')

@fire.route('/add', methods=['GET', 'POST'])
@login_required
def add():
    form = FireReportForm()
    if form.validate_on_submit():
        photo_path = None
        if form.photo.data:
            file = form.photo.data
            if file and allowed_file(file.filename):
                filename = secure_filename(f'{current_user.id}_{datetime.utcnow().strftime("%Y%m%d%H%M%S")}_{file.filename}')
                upload_folder = current_app.config['UPLOAD_FOLDER']
                if not os.path.exists(upload_folder):
                    os.makedirs(upload_folder)
                file_path = os.path.join(upload_folder, filename)
                file.save(file_path)
                photo_path = filename
        
        report = FireReport(
            user_id=current_user.id,
            title=form.title.data,
            description=form.description.data,
            latitude=form.latitude.data,
            longitude=form.longitude.data,
            location_name=form.location_name.data,
            fire_level=form.fire_level.data,
            photo_path=photo_path,
            status=FireReport.STATUS_PENDING
        )
        db.session.add(report)
        db.session.commit()
        flash('火情报告提交成功', 'success')
        return redirect(url_for('fire.list'))
    return render_template('fire/form.html', form=form, title='上报火情')

@fire.route('/<int:report_id>')
@login_required
def detail(report_id):
    report = FireReport.query.get_or_404(report_id)
    disposal_records = report.disposal_records.all()
    form = DisposalForm()
    return render_template('fire/detail.html', 
                         report=report,
                         disposal_records=disposal_records,
                         form=form,
                         title='火情详情')

@fire.route('/<int:report_id>/edit', methods=['GET', 'POST'])
@login_required
def edit(report_id):
    report = FireReport.query.get_or_404(report_id)
    if not current_user.is_admin() and report.user_id != current_user.id:
        flash('您没有权限编辑此报告', 'danger')
        return redirect(url_for('fire.list'))
    
    form = FireReportForm(obj=report)
    if form.validate_on_submit():
        if form.photo.data:
            file = form.photo.data
            if file and allowed_file(file.filename):
                filename = secure_filename(f'{current_user.id}_{datetime.utcnow().strftime("%Y%m%d%H%M%S")}_{file.filename}')
                upload_folder = current_app.config['UPLOAD_FOLDER']
                if not os.path.exists(upload_folder):
                    os.makedirs(upload_folder)
                file_path = os.path.join(upload_folder, filename)
                file.save(file_path)
                report.photo_path = filename
        
        report.title = form.title.data
        report.description = form.description.data
        report.latitude = form.latitude.data
        report.longitude = form.longitude.data
        report.location_name = form.location_name.data
        report.fire_level = form.fire_level.data
        
        db.session.commit()
        flash('火情报告已更新', 'success')
        return redirect(url_for('fire.detail', report_id=report_id))
    return render_template('fire/form.html', form=form, report=report, title='编辑火情')

@fire.route('/<int:report_id>/status', methods=['POST'])
@login_required
@admin_required
def change_status(report_id):
    report = FireReport.query.get_or_404(report_id)
    new_status = request.form.get('status')
    
    valid_statuses = [
        FireReport.STATUS_PENDING,
        FireReport.STATUS_CONFIRMED,
        FireReport.STATUS_PROCESSING,
        FireReport.STATUS_RESOLVED,
        FireReport.STATUS_CLOSED
    ]
    
    if new_status in valid_statuses:
        report.status = new_status
        db.session.commit()
        flash(f'火情状态已更新为: {report.get_status_text()}', 'success')
    else:
        flash('无效的状态', 'danger')
    
    return redirect(url_for('fire.detail', report_id=report_id))

@fire.route('/<int:report_id>/disposal', methods=['POST'])
@login_required
def add_disposal(report_id):
    report = FireReport.query.get_or_404(report_id)
    form = DisposalForm()
    
    if form.validate_on_submit():
        disposal = DisposalRecord(
            fire_report_id=report_id,
            user_id=current_user.id,
            action=form.action.data,
            description=form.description.data,
            resources_used=form.resources_used.data,
            result=form.result.data
        )
        db.session.add(disposal)
        db.session.commit()
        flash('处置记录已添加', 'success')
    else:
        for field, errors in form.errors.items():
            for error in errors:
                flash(f'{field}: {error}', 'danger')
    
    return redirect(url_for('fire.detail', report_id=report_id))

@fire.route('/my')
@login_required
def my_reports():
    page = request.args.get('page', 1, type=int)
    per_page = 10
    pagination = FireReport.query.filter_by(user_id=current_user.id).order_by(
        FireReport.created_at.desc()
    ).paginate(page=page, per_page=per_page, error_out=False)
    reports = pagination.items
    return render_template('fire/my.html', 
                         reports=reports,
                         pagination=pagination,
                         title='我的火情报告')
