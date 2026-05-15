import os
from datetime import timedelta

class Config:
    """Application configuration"""
    
    # Flask
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'dev-secret-key-change-in-production'
    DEBUG = os.environ.get('FLASK_ENV') == 'development'
    
    # Database
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or 'sqlite:///demandiq.db'
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ECHO = False
    
    # JWT
    JWT_SECRET_KEY = os.environ.get('JWT_SECRET_KEY') or 'jwt-secret-key'
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(hours=24)
    
    # File Upload
    UPLOAD_FOLDER = 'uploads'
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16MB max file size
    ALLOWED_EXTENSIONS = {'csv', 'xlsx', 'xls', 'jpg', 'jpeg', 'png'}
    
    # Social Media APIs
    REDDIT_CLIENT_ID = os.environ.get('REDDIT_CLIENT_ID')
    REDDIT_CLIENT_SECRET = os.environ.get('REDDIT_CLIENT_SECRET')
    INSTAGRAM_USERNAME = os.environ.get('INSTAGRAM_USERNAME')
    INSTAGRAM_PASSWORD = os.environ.get('INSTAGRAM_PASSWORD')
    
    # ML Models
    MODEL_PATH = 'models'
    FORECAST_HORIZON = 30  # Days to forecast
    LOOKBACK_PERIOD = 90   # Days to look back
    
    # Pagination
    ITEMS_PER_PAGE = 50
    
    # Scheduled Tasks
    ENABLE_SCHEDULER = True
    DATA_COLLECTION_INTERVAL = 3600  # 1 hour in seconds
    MODEL_TRAINING_INTERVAL = 86400  # 24 hours in seconds

    # ── Data Isolation ────────────────────────────────────────────────────────
    # When True, ML pipelines (validation / forecast) can use seeder/training
    # rows in addition to real CSV data — improves accuracy with sparse data.
    # When False, ML pipelines use only real (CSV-uploaded) data.
    USE_TRAINING_DATA_IN_VALIDATION = True

    # DEMO_MODE: when True every UI API ignores the is_training_data flag and
    # returns all rows (useful for demos / staging). Set False in production.
    DEMO_MODE = False