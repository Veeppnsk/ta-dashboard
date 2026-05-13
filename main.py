from flask import Blueprint, render_template, redirect, url_for, request, jsonify
from flask_login import current_user, login_required

main_bp = Blueprint('main', __name__)

@main_bp.route('/')
def index():
    """Home page - redirect to login or dashboard"""
    if current_user.is_authenticated:
        if current_user.is_instructor():
            return redirect(url_for('main.instructor_dashboard'))
        else:
            return redirect(url_for('main.student_dashboard'))
    return redirect(url_for('main.login'))

@main_bp.route('/login')
def login():
    """Login page"""
    if current_user.is_authenticated:
        if current_user.is_instructor():
            return redirect(url_for('main.instructor_dashboard'))
        else:
            return redirect(url_for('main.student_dashboard'))
    return render_template('login.html')

@main_bp.route('/register')
def register():
    """Register page"""
    if current_user.is_authenticated:
        if current_user.is_instructor():
            return redirect(url_for('main.instructor_dashboard'))
        else:
            return redirect(url_for('main.student_dashboard'))
    return render_template('register.html')

@main_bp.route('/instructor-dashboard')
@login_required
def instructor_dashboard():
    """Instructor analytics dashboard"""
    if not current_user.is_instructor():
        return redirect(url_for('main.student_dashboard'))
    return render_template('instructor_dashboard.html')

@main_bp.route('/student-dashboard')
@login_required
def student_dashboard():
    """Student personal dashboard"""
    if not current_user.is_student():
        return redirect(url_for('main.instructor_dashboard'))
    return render_template('student_dashboard.html')
