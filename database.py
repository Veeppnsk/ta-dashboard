from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
import json

db = SQLAlchemy()

class User(UserMixin, db.Model):
    """User model for both instructors and students"""
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(120), unique=True, nullable=False, index=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), default='student')  # 'student' or 'instructor'
    full_name = db.Column(db.String(120))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    last_login = db.Column(db.DateTime)
    is_active = db.Column(db.Boolean, default=True)
    
    # Relationships
    student_scores = db.relationship('StudentScore', backref='student', lazy=True, foreign_keys='StudentScore.student_id')
    created_assignments = db.relationship('Assignment', backref='instructor', lazy=True)
    
    def set_password(self, password):
        """Hash and set password"""
        self.password_hash = generate_password_hash(password, method='pbkdf2:sha256')
    
    def check_password(self, password):
        """Check if password matches hash"""
        return check_password_hash(self.password_hash, password)
    
    def is_instructor(self):
        return self.role == 'instructor'
    
    def is_student(self):
        return self.role == 'student'
    
    def to_dict(self):
        return {
            'id': self.id,
            'username': self.username,
            'email': self.email,
            'full_name': self.full_name,
            'role': self.role,
            'created_at': self.created_at.isoformat()
        }


class Assignment(db.Model):
    """Assignment model"""
    __tablename__ = 'assignments'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(255), nullable=False)
    description = db.Column(db.Text)
    instructor_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    rule_set_json = db.Column(db.Text)  # JSON string of rules applied
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    due_date = db.Column(db.DateTime)
    is_active = db.Column(db.Boolean, default=True)
    
    # Relationships
    scores = db.relationship('StudentScore', backref='assignment', lazy=True, cascade='all, delete-orphan')
    
    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'description': self.description,
            'instructor_id': self.instructor_id,
            'created_at': self.created_at.isoformat(),
            'due_date': self.due_date.isoformat() if self.due_date else None,
            'is_active': self.is_active
        }


class StudentScore(db.Model):
    """Student score for each assignment"""
    __tablename__ = 'student_scores'
    
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    assignment_id = db.Column(db.Integer, db.ForeignKey('assignments.id'), nullable=False, index=True)
    overall_score = db.Column(db.Float, nullable=False)  # 0-100
    total_rules_checked = db.Column(db.Integer, default=0)
    rules_passed = db.Column(db.Integer, default=0)
    rules_failed = db.Column(db.Integer, default=0)
    detailed_scores = db.Column(db.Text)  # JSON string with rule-level details
    submission_timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    
    def to_dict(self):
        return {
            'id': self.id,
            'student_id': self.student_id,
            'student_name': self.student.full_name or self.student.username,
            'assignment_id': self.assignment_id,
            'assignment_name': self.assignment.name,
            'overall_score': self.overall_score,
            'total_rules_checked': self.total_rules_checked,
            'rules_passed': self.rules_passed,
            'rules_failed': self.rules_failed,
            'submission_timestamp': self.submission_timestamp.isoformat()
        }
    
    def set_detailed_scores(self, scores_dict):
        """Store detailed scores as JSON"""
        self.detailed_scores = json.dumps(scores_dict)
    
    def get_detailed_scores(self):
        """Retrieve detailed scores from JSON"""
        return json.loads(self.detailed_scores) if self.detailed_scores else {}


def init_db(app):
    """Initialize database"""
    with app.app_context():
        db.create_all()
