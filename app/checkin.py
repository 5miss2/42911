import os
import math
from flask import render_template, redirect, url_for, flash, request, current_app, session
from flask_login import login_required, current_user
from werkzeug.utils import secure_filename
from app import db
from app.checkin import checkin
from app.models import CheckinRecord, LookoutPoint, PatrolRoute
from app.forms import CheckinForm, RouteCheckinForm
from datetime import datetime, timedelta

CHECKIN_INTERVAL_MINUTES = 30
MAX_DISTANCE_METERS = 1000

def allowed_file(filename):
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in current_app.config['ALLOWED_EXTENSIONS']

def calculate_distance(lat1, lon1, lat2, lon2):
    if not lat1 or not lon1 or not lat2 or not lon2:
        return None
    R = 6371000
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    delta_phi = math.radians(lat2 - lat1)
    delta_lambda = math.radians(lon2 - lon1)
    
    a = math.sin(delta_phi/2)**2 + math.cos(phi1) * math.cos(phi2) * math.sin(delta_lambda/2)**2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))
    return R * c

def check_recent_checkin(user_id, lookout_id, minutes=CHECKIN_INTERVAL_MINUTES):
    time_threshold = datetime.utcnow() - timedelta(minutes=minutes)
    recent = CheckinRecord.query.filter(
        CheckinRecord.user_id == user_id,
        CheckinRecord.lookout_id == lookout_id,
        CheckinRecord.checkin_time >= time_threshold
    ).first()
    return recent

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
    lookouts = LookoutPoint.query.filter_by(is_active=True).all()
    
    today_start = datetime.combine(datetime.utcnow().date(), datetime.min.time())
    today_checkins = CheckinRecord.query.filter(
        CheckinRecord.user_id == current_user.id,
        CheckinRecord.checkin_time >= today_start
    ).all()
    today_lookout_ids = set([r.lookout_id for r in today_checkins])
    
    lookout_choices = []
    for l in lookouts:
        status = ' (已打卡)' if l.id in today_lookout_ids else ''
        lookout_choices.append((l.id, f'{l.code} - {l.name}{status}'))
    
    form.lookout_id.choices = [(0, '请选择瞭望点')] + lookout_choices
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
        
        recent_checkin = check_recent_checkin(current_user.id, lookout.id)
        if recent_checkin:
            minutes_left = CHECKIN_INTERVAL_MINUTES - int((datetime.utcnow() - recent_checkin.checkin_time).total_seconds() / 60)
            flash(f'{lookout.name}在{CHECKIN_INTERVAL_MINUTES}分钟内已打卡，请{minutes_left}分钟后再试', 'warning')
            return redirect(url_for('checkin.add'))
        
        distance = None
        is_valid = True
        valid_reason = None
        
        if form.latitude.data and form.longitude.data and lookout.latitude and lookout.longitude:
            distance = calculate_distance(
                form.latitude.data, form.longitude.data,
                lookout.latitude, lookout.longitude
            )
            if distance and distance > MAX_DISTANCE_METERS:
                is_valid = False
                valid_reason = f'打卡位置距离瞭望点{int(distance)}米，超出{MAX_DISTANCE_METERS}米限制'
        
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
            distance=distance,
            photo_path=photo_path,
            remarks=form.remarks.data,
            is_valid=is_valid,
            valid_reason=valid_reason
        )
        db.session.add(record)
        db.session.commit()
        
        if not is_valid:
            flash(f'打卡成功，但位置验证未通过：{valid_reason}', 'warning')
        else:
            flash('打卡成功', 'success')
        
        return redirect(url_for('checkin.list'))
    
    return render_template('checkin/form.html', form=form, title='定点打卡')

@checkin.route('/route', methods=['GET', 'POST'])
@login_required
def route_checkin():
    form = RouteCheckinForm()
    form.route_id.choices = [(0, '请选择巡查路线')] + [
        (r.id, f'{r.code} - {r.name}') 
        for r in PatrolRoute.query.filter_by(is_active=True).all()
    ]
    
    current_lookout = None
    next_lookout = None
    completed_lookouts = []
    completed_lookout_objects = []
    route_progress = None
    
    if 'route_checkin' in session:
        route_id = session['route_checkin']['route_id']
        route = PatrolRoute.query.get(route_id)
        lookouts = list(route.lookouts)
        current_index = session['route_checkin']['current_index']
        
        if current_index < len(lookouts):
            current_lookout = lookouts[current_index]
            if current_index + 1 < len(lookouts):
                next_lookout = lookouts[current_index + 1]
        
        completed_lookouts = session['route_checkin']['completed_lookouts']
        completed_lookout_objects = [LookoutPoint.query.get(lid) for lid in completed_lookouts if LookoutPoint.query.get(lid)]
        
        if request.method == 'POST' and 'checkin' in request.form:
            lookout_id = int(request.form['lookout_id'])
            
            recent_checkin = check_recent_checkin(current_user.id, lookout_id)
            if recent_checkin:
                flash(f'{current_lookout.name}在{CHECKIN_INTERVAL_MINUTES}分钟内已打卡', 'warning')
                return redirect(url_for('checkin.route_checkin'))
            
            distance = None
            is_valid = True
            valid_reason = None
            latitude = request.form.get('latitude', type=float)
            longitude = request.form.get('longitude', type=float)
            
            if latitude and longitude and current_lookout.latitude and current_lookout.longitude:
                distance = calculate_distance(
                    latitude, longitude,
                    current_lookout.latitude, current_lookout.longitude
                )
                if distance and distance > MAX_DISTANCE_METERS:
                    is_valid = False
                    valid_reason = f'打卡位置距离瞭望点{int(distance)}米，超出{MAX_DISTANCE_METERS}米限制'
            
            record = CheckinRecord(
                user_id=current_user.id,
                lookout_id=lookout_id,
                route_id=route_id,
                latitude=latitude,
                longitude=longitude,
                distance=distance,
                is_valid=is_valid,
                valid_reason=valid_reason
            )
            db.session.add(record)
            db.session.commit()
            
            completed_lookouts.append(lookout_id)
            session['route_checkin']['completed_lookouts'] = completed_lookouts
            
            if current_index + 1 < len(lookouts):
                session['route_checkin']['current_index'] = current_index + 1
                flash(f'{current_lookout.name}打卡成功，下一个：{next_lookout.name}', 'success')
            else:
                session.pop('route_checkin', None)
                flash('路线打卡全部完成！', 'success')
                return redirect(url_for('checkin.list'))
            
            return redirect(url_for('checkin.route_checkin'))
        
        if request.method == 'POST' and 'finish' in request.form:
            session.pop('route_checkin', None)
            flash('已退出路线打卡模式', 'info')
            return redirect(url_for('checkin.add'))
    
    if form.validate_on_submit():
        if form.route_id.data == 0:
            flash('请选择巡查路线', 'danger')
            return redirect(url_for('checkin.route_checkin'))
        
        route = PatrolRoute.query.get(form.route_id.data)
        if not route or not route.lookouts:
            flash('该路线没有关联的瞭望点', 'danger')
            return redirect(url_for('checkin.route_checkin'))
        
        session['route_checkin'] = {
            'route_id': form.route_id.data,
            'current_index': 0,
            'completed_lookouts': []
        }
        
        flash(f'已进入路线打卡模式：{route.name}', 'success')
        return redirect(url_for('checkin.route_checkin'))
    
    if 'route_checkin' in session:
        route_id = session['route_checkin']['route_id']
        route = PatrolRoute.query.get(route_id)
        total = len(list(route.lookouts))
        completed = len(session['route_checkin']['completed_lookouts'])
        route_progress = {'completed': completed, 'total': total}
    
    return render_template('checkin/route_checkin.html', 
                         form=form, 
                         current_lookout=current_lookout,
                         next_lookout=next_lookout,
                         completed_lookouts=completed_lookouts,
                         completed_lookout_objects=completed_lookout_objects,
                         route_progress=route_progress,
                         title='路线打卡')

@checkin.route('/<int:record_id>')
@login_required
def detail(record_id):
    record = CheckinRecord.query.get_or_404(record_id)
    if not current_user.is_admin() and record.user_id != current_user.id:
        flash('您没有权限查看此记录', 'danger')
        return redirect(url_for('checkin.list'))
    
    valid_class, valid_text = record.get_valid_status()
    
    return render_template('checkin/detail.html', 
                         record=record,
                         valid_class=valid_class,
                         valid_text=valid_text,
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
    
    lookouts = LookoutPoint.query.filter_by(is_active=True).all()
    today_lookout_ids = set([r.lookout_id for r in records])
    
    lookout_status = []
    for l in lookouts:
        checked_in = l.id in today_lookout_ids
        last_record = CheckinRecord.query.filter(
            CheckinRecord.user_id == current_user.id,
            CheckinRecord.lookout_id == l.id,
            CheckinRecord.checkin_time >= today_start
        ).first()
        lookout_status.append({
            'lookout': l,
            'checked_in': checked_in,
            'last_checkin': last_record.checkin_time if last_record else None
        })
    
    stats = {
        'total_lookouts': len(lookouts),
        'checked_in_count': len(today_lookout_ids),
        'unchecked_count': len(lookouts) - len(today_lookout_ids)
    }
    
    return render_template('checkin/today.html', 
                         records=records,
                         lookout_status=lookout_status,
                         stats=stats,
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
    
    total_checkins = CheckinRecord.query.filter_by(user_id=current_user.id).count()
    
    return render_template('checkin/my.html', 
                         records=records,
                         pagination=pagination,
                         total_checkins=total_checkins,
                         title='我的打卡记录')

@checkin.route('/stats')
@login_required
def stats():
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')
    
    query = CheckinRecord.query.filter_by(user_id=current_user.id)
    
    if start_date:
        try:
            start_dt = datetime.strptime(start_date, '%Y-%m-%d')
            query = query.filter(CheckinRecord.checkin_time >= start_dt)
        except:
            pass
    
    if end_date:
        try:
            end_dt = datetime.strptime(end_date, '%Y-%m-%d') + timedelta(days=1)
            query = query.filter(CheckinRecord.checkin_time < end_dt)
        except:
            pass
    
    records = query.all()
    
    daily_stats = {}
    for record in records:
        date_key = record.checkin_time.date().strftime('%Y-%m-%d')
        if date_key not in daily_stats:
            daily_stats[date_key] = {'count': 0, 'valid': 0}
        daily_stats[date_key]['count'] += 1
        if record.is_valid:
            daily_stats[date_key]['valid'] += 1
    
    valid_count = sum(1 for r in records if r.is_valid)
    invalid_count = len(records) - valid_count
    
    monthly_stats = {}
    for record in records:
        month_key = record.checkin_time.strftime('%Y-%m')
        if month_key not in monthly_stats:
            monthly_stats[month_key] = 0
        monthly_stats[month_key] += 1
    
    return render_template('checkin/stats.html', 
                         daily_stats=daily_stats,
                         monthly_stats=monthly_stats,
                         total_count=len(records),
                         valid_count=valid_count,
                         invalid_count=invalid_count,
                         start_date=start_date,
                         end_date=end_date,
                         title='打卡统计')
