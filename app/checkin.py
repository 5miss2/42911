import os
from flask import render_template, redirect, url_for, flash, request, current_app
from flask_login import login_required, current_user
from werkzeug.utils import secure_filename
from app import db
from app.checkin import checkin
from app.models import CheckinRecord, LookoutPoint, PatrolRoute
from app.forms import CheckinForm
from datetime import datetime

def allowed_file(filename):
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in current_app.config['ALLOWED_EXTENSIONS']

@checkin.route('/')
@login_required
def list():
    page = request.args.get('page', 1, type=int)
    per_page = 10
    
    query = CheckinRecord.query
    if not current_user.is_admin():
        query = query.filter_by(user_id=current_user.id)
    
    pagination = query.order_by(CheckinRecord.checkin_time.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    records = pagination.items
    return render_template('checkin/list.html', 
                         records=records, 
                         pagination=pagination,
                         title='打卡记录')

@checkin.route('/add', methods=['GET', 'POST'])
@login_required
def add():
    form = CheckinForm()
    form.lookout_id.choices = [(0, '请选择瞭望点')] + [
        (l.id, f'{l.code} - {l.name}') 
        for l in LookoutPoint.query.filter_by(is_active=True).all()
    ]
    form.route_id.choices = [(0, '无路线')] + [
        (r.id, f'{r.code} - {r.name}') 
        for r in PatrolRoute.query.filter_by(is_active=True).all()
    ]
    
    if form.validate_on_submit():
        if form.lookout_id.data == 0:
            flash('请选择瞭望点', 'danger')
            return redirect(url_for('checkin.add'))
        
        lookout = LookoutPoint.query.get(form.lookout_id.data)
        if not lookout:
            flash('瞭望点不存在', 'danger')
            return redirect(url_for('checkin.add'))
        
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
        
        route_id = form.route_id.data if form.route_id.data != 0 else None
        
        record = CheckinRecord(
            user_id=current_user.id,
            lookout_id=form.lookout_id.data,
            route_id=route_id,
            latitude=form.latitude.data,
            longitude=form.longitude.data,
            photo_path=photo_path,
            remarks=form.remarks.data
        )
        db.session.add(record)
        db.session.commit()
        flash('打卡成功', 'success')
        return redirect(url_for('checkin.list'))
    
    return render_template('checkin/form.html', form=form, title='定点打卡')

@checkin.route('/<int:record_id>')
@login_required
def detail(record_id):
    record = CheckinRecord.query.get_or_404(record_id)
    if not current_user.is_admin() and record.user_id != current_user.id:
        flash('您没有权限查看此记录', 'danger')
        return redirect(url_for('checkin.list'))
    return render_template('checkin/detail.html', 
                         record=record,
                         title='打卡记录详情')

@checkin.route('/today')
@login_required
def today():
    today = datetime.utcnow().date()
    today_start = datetime.combine(today, datetime.min.time())
    
    query = CheckinRecord.query.filter(CheckinRecord.checkin_time >= today_start)
    if not current_user.is_admin():
        query = query.filter_by(user_id=current_user.id)
    
    records = query.order_by(CheckinRecord.checkin_time.desc()).all()
    return render_template('checkin/today.html', 
                         records=records,
                         title='今日打卡')

@checkin.route('/my')
@login_required
def my():
    page = request.args.get('page', 1, type=int)
    per_page = 10
    pagination = CheckinRecord.query.filter_by(user_id=current_user.id).order_by(
        CheckinRecord.checkin_time.desc()
    ).paginate(page=page, per_page=per_page, error_out=False)
    records = pagination.items
    return render_template('checkin/my.html', 
                         records=records,
                         pagination=pagination,
                         title='我的打卡记录')
