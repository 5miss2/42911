from flask import render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from app import db
from app.report import report
from app.models import PatrolReport, PatrolRoute
from app.forms import PatrolReportForm
from app.auth import admin_required

@report.route('/')
@login_required
def list():
    page = request.args.get('page', 1, type=int)
    per_page = 10
    status_filter = request.args.get('status', '')
    
    query = PatrolReport.query
    if not current_user.is_admin():
        query = query.filter_by(user_id=current_user.id)
    if status_filter:
        query = query.filter_by(status=status_filter)
    
    pagination = query.order_by(PatrolReport.created_at.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    reports = pagination.items
    
    statuses = [
        ('', '全部状态'),
        ('draft', '草稿'),
        ('submitted', '已提交'),
        ('approved', '已审批'),
        ('rejected', '已驳回')
    ]
    
    return render_template('report/list.html', 
                         reports=reports, 
                         pagination=pagination,
                         status_filter=status_filter,
                         statuses=statuses,
                         title='巡查报告')

@report.route('/add', methods=['GET', 'POST'])
@login_required
def add():
    form = PatrolReportForm()
    form.route_id.choices = [(0, '无路线')] + [
        (r.id, f'{r.code} - {r.name}') 
        for r in PatrolRoute.query.filter_by(is_active=True).all()
    ]
    
    if form.validate_on_submit():
        route_id = form.route_id.data if form.route_id.data != 0 else None
        
        report = PatrolReport(
            user_id=current_user.id,
            title=form.title.data,
            content=form.content.data,
            route_id=route_id,
            checkin_count=form.checkin_count.data,
            issues_found=form.issues_found.data,
            suggestions=form.suggestions.data,
            status=PatrolReport.STATUS_DRAFT
        )
        
        if form.submit_and_submit.data:
            report.status = PatrolReport.STATUS_SUBMITTED
        
        db.session.add(report)
        db.session.commit()
        
        if form.submit_and_submit.data:
            flash('巡查报告已提交审核', 'success')
        else:
            flash('巡查报告已保存为草稿', 'success')
        
        return redirect(url_for('report.list'))
    
    return render_template('report/form.html', form=form, title='创建报告')

@report.route('/<int:report_id>')
@login_required
def detail(report_id):
    report = PatrolReport.query.get_or_404(report_id)
    if not current_user.is_admin() and report.user_id != current_user.id:
        flash('您没有权限查看此报告', 'danger')
        return redirect(url_for('report.list'))
    return render_template('report/detail.html', 
                         report=report,
                         title='报告详情')

@report.route('/<int:report_id>/edit', methods=['GET', 'POST'])
@login_required
def edit(report_id):
    report = PatrolReport.query.get_or_404(report_id)
    if not current_user.is_admin() and report.user_id != current_user.id:
        flash('您没有权限编辑此报告', 'danger')
        return redirect(url_for('report.list'))
    
    if report.status != PatrolReport.STATUS_DRAFT and not current_user.is_admin():
        flash('只有草稿状态的报告可以编辑', 'danger')
        return redirect(url_for('report.detail', report_id=report_id))
    
    form = PatrolReportForm(obj=report)
    form.route_id.choices = [(0, '无路线')] + [
        (r.id, f'{r.code} - {r.name}') 
        for r in PatrolRoute.query.filter_by(is_active=True).all()
    ]
    
    if form.validate_on_submit():
        report.title = form.title.data
        report.content = form.content.data
        report.route_id = form.route_id.data if form.route_id.data != 0 else None
        report.checkin_count = form.checkin_count.data
        report.issues_found = form.issues_found.data
        report.suggestions = form.suggestions.data
        
        if form.submit_and_submit.data:
            report.status = PatrolReport.STATUS_SUBMITTED
        
        db.session.commit()
        
        if form.submit_and_submit.data:
            flash('巡查报告已提交审核', 'success')
        else:
            flash('巡查报告已更新', 'success')
        
        return redirect(url_for('report.detail', report_id=report_id))
    
    return render_template('report/form.html', form=form, report=report, title='编辑报告')

@report.route('/<int:report_id>/submit', methods=['POST'])
@login_required
def submit(report_id):
    report = PatrolReport.query.get_or_404(report_id)
    if not current_user.is_admin() and report.user_id != current_user.id:
        flash('您没有权限操作此报告', 'danger')
        return redirect(url_for('report.list'))
    
    if report.status != PatrolReport.STATUS_DRAFT:
        flash('只有草稿状态的报告可以提交', 'danger')
        return redirect(url_for('report.detail', report_id=report_id))
    
    report.status = PatrolReport.STATUS_SUBMITTED
    db.session.commit()
    flash('巡查报告已提交审核', 'success')
    return redirect(url_for('report.detail', report_id=report_id))

@report.route('/<int:report_id>/review', methods=['GET', 'POST'])
@login_required
@admin_required
def review(report_id):
    report = PatrolReport.query.get_or_404(report_id)
    
    if report.status != PatrolReport.STATUS_SUBMITTED:
        flash('只有已提交的报告可以审批', 'danger')
        return redirect(url_for('report.detail', report_id=report_id))
    
    if request.method == 'POST':
        action = request.form.get('action')
        comments = request.form.get('comments', '')
        
        if action == 'approve':
            report.status = PatrolReport.STATUS_APPROVED
        elif action == 'reject':
            report.status = PatrolReport.STATUS_REJECTED
        else:
            flash('无效的操作', 'danger')
            return redirect(url_for('report.review', report_id=report_id))
        
        report.reviewer_id = current_user.id
        report.review_comments = comments
        db.session.commit()
        
        flash(f'报告已{"审批通过" if action == "approve" else "驳回"}', 'success')
        return redirect(url_for('report.detail', report_id=report_id))
    
    return render_template('report/review.html', 
                         report=report,
                         title='审批报告')

@report.route('/my')
@login_required
def my_reports():
    page = request.args.get('page', 1, type=int)
    per_page = 10
    pagination = PatrolReport.query.filter_by(user_id=current_user.id).order_by(
        PatrolReport.created_at.desc()
    ).paginate(page=page, per_page=per_page, error_out=False)
    reports = pagination.items
    return render_template('report/my.html', 
                         reports=reports,
                         pagination=pagination,
                         title='我的报告')

@report.route('/pending')
@login_required
@admin_required
def pending():
    page = request.args.get('page', 1, type=int)
    per_page = 10
    pagination = PatrolReport.query.filter_by(status=PatrolReport.STATUS_SUBMITTED).order_by(
        PatrolReport.created_at.desc()
    ).paginate(page=page, per_page=per_page, error_out=False)
    reports = pagination.items
    return render_template('report/pending.html', 
                         reports=reports,
                         pagination=pagination,
                         title='待审批报告')
