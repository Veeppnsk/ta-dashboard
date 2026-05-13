from flask import Blueprint, request, jsonify, current_app, make_response
from flask_login import current_user, login_required
from database import db, User, Assignment, StudentScore
from datetime import datetime
import csv
import io
from functools import wraps

api_bp = Blueprint('api', __name__, url_prefix='/api')

# Decorator for instructor-only endpoints
def instructor_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated or not current_user.is_instructor():
            return jsonify({'error': 'Instructor access required'}), 403
        return f(*args, **kwargs)
    return decorated_function

# Decorator for student-only endpoints
def student_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated or not current_user.is_student():
            return jsonify({'error': 'Student access required'}), 403
        return f(*args, **kwargs)
    return decorated_function


# ============ INSTRUCTOR ENDPOINTS ============

@api_bp.route('/assignments', methods=['GET'])
@login_required
def get_assignments():
    """Get assignments (instructor: all, student: none)"""
    if current_user.is_instructor():
        # Instructor sees their assignments
        assignments = Assignment.query.filter_by(instructor_id=current_user.id).all()
    else:
        # Students can't list assignments directly (they see scores)
        return jsonify({'error': 'Student access denied'}), 403
    
    return jsonify([a.to_dict() for a in assignments]), 200


@api_bp.route('/assignments', methods=['POST'])
@instructor_required
def create_assignment():
    """Create a new assignment (instructor only)"""
    data = request.get_json()
    
    if not data or not data.get('name'):
        return jsonify({'error': 'Assignment name required'}), 400
    
    assignment = Assignment(
        name=data['name'],
        description=data.get('description', ''),
        instructor_id=current_user.id,
        rule_set_json=data.get('rule_set_json'),
        due_date=datetime.fromisoformat(data['due_date']) if data.get('due_date') else None
    )
    
    try:
        db.session.add(assignment)
        db.session.commit()
        return jsonify({
            'message': 'Assignment created',
            'assignment': assignment.to_dict()
        }), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


@api_bp.route('/scores/submit', methods=['POST'])
@instructor_required
def submit_score():
    """Submit student score (from Revit batch check)"""
    data = request.get_json()
    
    # Validate required fields
    required = ['student_id', 'assignment_id', 'overall_score', 'rules_passed', 'rules_failed']
    if not all(field in data for field in required):
        return jsonify({'error': 'Missing required fields'}), 400
    
    # Verify student exists
    student = User.query.get(data['student_id'])
    if not student or not student.is_student():
        return jsonify({'error': 'Student not found'}), 404
    
    # Verify assignment exists and belongs to instructor
    assignment = Assignment.query.get(data['assignment_id'])
    if not assignment or assignment.instructor_id != current_user.id:
        return jsonify({'error': 'Assignment not found'}), 404
    
    # Check if score already exists
    existing_score = StudentScore.query.filter_by(
        student_id=data['student_id'],
        assignment_id=data['assignment_id']
    ).first()
    
    if existing_score:
        # Update existing
        existing_score.overall_score = data['overall_score']
        existing_score.rules_passed = data['rules_passed']
        existing_score.rules_failed = data['rules_failed']
        existing_score.total_rules_checked = data.get('total_rules_checked', 
                                                       data['rules_passed'] + data['rules_failed'])
        existing_score.submission_timestamp = datetime.utcnow()
        if data.get('detailed_scores'):
            existing_score.set_detailed_scores(data['detailed_scores'])
        score = existing_score
    else:
        # Create new
        score = StudentScore(
            student_id=data['student_id'],
            assignment_id=data['assignment_id'],
            overall_score=data['overall_score'],
            rules_passed=data['rules_passed'],
            rules_failed=data['rules_failed'],
            total_rules_checked=data.get('total_rules_checked', 
                                        data['rules_passed'] + data['rules_failed'])
        )
        if data.get('detailed_scores'):
            score.set_detailed_scores(data['detailed_scores'])
        db.session.add(score)
    
    try:
        db.session.commit()
        return jsonify({
            'message': 'Score recorded',
            'score': score.to_dict()
        }), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


@api_bp.route('/assignments/<int:assignment_id>/scores', methods=['GET'])
@instructor_required
def get_assignment_scores(assignment_id):
    """Get all scores for an assignment (instructor only)"""
    assignment = Assignment.query.get(assignment_id)
    
    if not assignment or assignment.instructor_id != current_user.id:
        return jsonify({'error': 'Assignment not found'}), 404
    
    scores = StudentScore.query.filter_by(assignment_id=assignment_id).all()
    return jsonify([s.to_dict() for s in scores]), 200


@api_bp.route('/assignments/<int:assignment_id>/csv-export', methods=['GET'])
@instructor_required
def export_csv(assignment_id):
    """Export assignment scores as CSV (instructor only)"""
    assignment = Assignment.query.get(assignment_id)
    
    if not assignment or assignment.instructor_id != current_user.id:
        return jsonify({'error': 'Assignment not found'}), 404
    
    scores = StudentScore.query.filter_by(assignment_id=assignment_id).all()
    
    # Create CSV in memory
    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=[
        'Student Name', 'Email', 'Overall Score', 'Rules Passed', 'Rules Failed',
        'Total Rules Checked', 'Submission Date'
    ])
    writer.writeheader()
    
    for score in scores:
        writer.writerow({
            'Student Name': score.student.full_name or score.student.username,
            'Email': score.student.email,
            'Overall Score': score.overall_score,
            'Rules Passed': score.rules_passed,
            'Rules Failed': score.rules_failed,
            'Total Rules Checked': score.total_rules_checked,
            'Submission Date': score.submission_timestamp.strftime('%Y-%m-%d %H:%M:%S')
        })
    
    # Create response
    output.seek(0)
    response = make_response(output.getvalue())
    response.headers['Content-Disposition'] = f'attachment; filename="{assignment.name}_scores.csv"'
    response.headers['Content-Type'] = 'text/csv'
    
    return response, 200


@api_bp.route('/class-stats/<int:assignment_id>', methods=['GET'])
@instructor_required
def get_class_stats(assignment_id):
    """Get class statistics for an assignment"""
    assignment = Assignment.query.get(assignment_id)
    
    if not assignment or assignment.instructor_id != current_user.id:
        return jsonify({'error': 'Assignment not found'}), 404
    
    scores = StudentScore.query.filter_by(assignment_id=assignment_id).all()
    
    if not scores:
        return jsonify({'error': 'No scores yet'}), 404
    
    overall_scores = [s.overall_score for s in scores]
    
    stats = {
        'average': sum(overall_scores) / len(overall_scores),
        'highest': max(overall_scores),
        'lowest': min(overall_scores),
        'total_submissions': len(scores),
        'total_students': len(set(s.student_id for s in scores))
    }
    
    return jsonify(stats), 200


# ============ STUDENT ENDPOINTS ============

@api_bp.route('/student/scores', methods=['GET'])
@student_required
def get_student_scores():
    """Get current student's scores across all assignments"""
    scores = StudentScore.query.filter_by(student_id=current_user.id).all()
    return jsonify([s.to_dict() for s in scores]), 200


@api_bp.route('/student/scores/<int:assignment_id>', methods=['GET'])
@student_required
def get_student_score(assignment_id):
    """Get current student's score for specific assignment"""
    score = StudentScore.query.filter_by(
        student_id=current_user.id,
        assignment_id=assignment_id
    ).first()
    
    if not score:
        return jsonify({'error': 'Score not found'}), 404
    
    return jsonify(score.to_dict()), 200


@api_bp.route('/student/statistics', methods=['GET'])
@student_required
def get_student_statistics():
    """Get student's overall statistics"""
    scores = StudentScore.query.filter_by(student_id=current_user.id).all()
    
    if not scores:
        return jsonify({'error': 'No scores yet'}), 404
    
    overall_scores = [s.overall_score for s in scores]
    
    stats = {
        'average_score': sum(overall_scores) / len(overall_scores),
        'highest_score': max(overall_scores),
        'lowest_score': min(overall_scores),
        'total_assignments': len(scores),
        'assignments_completed': len([s for s in scores if s.overall_score > 0])
    }
    
    return jsonify(stats), 200


# ============ ADMIN/UTILITY ENDPOINTS ============

@api_bp.route('/users', methods=['GET'])
@instructor_required
def list_users():
    """List all users (instructor only)"""
    users = User.query.all()
    return jsonify([u.to_dict() for u in users]), 200


@api_bp.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint for Cloud Run"""
    return jsonify({'status': 'ok'}), 200
