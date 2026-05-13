import os
from datetime import timedelta

class Config:
    """Base configuration"""
    SECRET_KEY = os.getenv('SECRET_KEY', 'dev-key-change-in-production')
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    PERMANENT_SESSION_LIFETIME = timedelta(days=7)
    SESSION_COOKIE_SECURE = True
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = 'Lax'

class DevelopmentConfig(Config):
    """Development environment"""
    DEBUG = True
    SQLALCHEMY_DATABASE_URI = 'sqlite:///ta_dashboard.db'
    SESSION_COOKIE_SECURE = False

class ProductionConfig(Config):
    """Production environment for Google Cloud Run"""
    DEBUG = False
    # Use Cloud SQL PostgreSQL in production
    # Format: postgresql://user:password@/dbname?unix_socket_dir=/cloudsql/INSTANCE_CONNECTION_NAME
    SQLALCHEMY_DATABASE_URI = os.getenv(
        'DATABASE_URL',
        'sqlite:///ta_dashboard.db'
    )
    
class TestingConfig(Config):
    """Testing environment"""
    TESTING = True
    SQLALCHEMY_DATABASE_URI = 'sqlite:///:memory:'
    WTF_CSRF_ENABLED = False

config = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'testing': TestingConfig,
    'default': DevelopmentConfig
}
