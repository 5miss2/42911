from flask import render_template
from flask_login import login_required, current_user
from app.main import main
from app.models import User, LookoutPoint, PatrolRoute, CheckinRecord, FireReport, FireWarning, PatrolReport
from datetime import datetime, timedelta

@main.route('/')
@login_required
def index():
    today = datetime.utcnow().date()
    today_start = datetime.combine(today, datetime.min.time())
    
    stats = {
        'total_users': User.query.count(),
        'total_lookouts': LookoutPoint.query.count(),
        'total_routes': PatrolRoute.query.count(),
        'today_checkins': CheckinRecord.query.filter(CheckinRecord.checkin_time >= today_start).count(),
        'pending_fires': FireReport.query.filter_by(status=FireReport.STATUS_PENDING).count(),
        'processing_fires': FireReport.query.filter_by(status=FireReport.STATUS_PROCESSING).count(),
        'active_warnings': FireWarning.query.filter_by(is_active=True).count(),
        'total_reports': PatrolReport.query.count()
    }
    
    recent_checkins = CheckinRecord.query.order_by(CheckinRecord.checkin_time.desc()).limit(10).all()
    recent_fires = FireReport.query.order_by(FireReport.created_at.desc()).limit(5).all()
    active_warnings = FireWarning.query.filter_by(is_active=True).order_by(FireWarning.created_at.desc()).limit(5).all()
    
    return render_template('main/index.html', 
                         stats=stats,
                         recent_checkins=recent_checkins,
                         recent_fires=recent_fires,
                         active_warnings=active_warnings,
                         title='系统首页')

@main.route('/dashboard')
@login_required
def dashboard():
    return index()
