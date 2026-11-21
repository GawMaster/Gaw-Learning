import os
from datetime import timedelta
from urllib.parse import quote_plus
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

class Config:
    # App Security
    SECRET_KEY = os.environ.get('SECRET_KEY', 'dev-secret-key')

    # Session Cookie Security Rules
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SECURE = os.environ.get('FLASK_ENV') == 'production'  # True in production (HTTPS), False in dev
    SESSION_COOKIE_SAMESITE = 'Lax'
    PERMANENT_SESSION_LIFETIME = timedelta(minutes=60)

    # Local MySQL Connection Details
    USER = os.getenv('DB_USER', 'root')
    PASSWORD = quote_plus(os.getenv('DB_PASSWORD', 'mysecretpassword')) # URL-encode special characters
    HOST = os.getenv('DB_HOST', '127.0.0.1')
    PORT = os.getenv('DB_PORT', '3306')
    DB_NAME = os.getenv('DB_NAME', 'gaw_learing')

    # Construct SQLAlchemy Database URI (No SSL required for local setup)
    SQLALCHEMY_DATABASE_URI = (
        f'mysql+pymysql://{USER}:{PASSWORD}@{HOST}:{PORT}/{DB_NAME}'
    )

    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    # Connection Pool Optimizations
    SQLALCHEMY_ENGINE_OPTIONS = {
        "pool_recycle": 280,
        "pool_pre_ping": True  # Tests connections before running queries
    }

    # AWS S3 Configurationsimport os
from datetime import timedelta
from urllib.parse import quote_plus
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

class Config:
    # App Security
    SECRET_KEY = os.environ.get('SECRET_KEY', 'dev-secret-key')

    # Session Cookie Security Rules
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SECURE = os.environ.get('FLASK_ENV') == 'production'  # True in production (HTTPS), False in dev
    SESSION_COOKIE_SAMESITE = 'Lax'
    PERMANENT_SESSION_LIFETIME = timedelta(minutes=60)

    # Local MySQL Connection Details
    USER = os.getenv('DB_USER', 'root')
    PASSWORD = quote_plus(os.getenv('DB_PASSWORD', 'mysecretpassword')) # URL-encode special characters
    HOST = os.getenv('DB_HOST', '127.0.0.1')
    PORT = os.getenv('DB_PORT', '3306')
    DB_NAME = os.getenv('DB_NAME', 'my_local_db')

    # Construct SQLAlchemy Database URI (No SSL required for local setup)
    SQLALCHEMY_DATABASE_URI = (
        f'mysql+pymysql://{USER}:{PASSWORD}@{HOST}:{PORT}/{DB_NAME}'
    )

    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    # Connection Pool Optimizations
    SQLALCHEMY_ENGINE_OPTIONS = {
        "pool_recycle": 280,
        "pool_pre_ping": True  # Tests connections before running queries
    }

    # AWS S3 Configurations
    AWS_ACCESS_KEY_ID = os.getenv("AWS_ACCESS_KEY_ID")
    AWS_SECRET_ACCESS_KEY = os.getenv("AWS_SECRET_ACCESS_KEY")
    AWS_REGION = os.getenv("AWS_REGION", "us-east-1")
    S3_BUCKET_NAME = os.getenv("S3_BUCKET_NAME")

    # Local Upload Fallback Directory
    UPLOAD_FOLDER = os.path.join(os.path.abspath(os.path.dirname(__file__)), 'uploads')

    # Check if valid S3 credentials exist
    USE_S3 = bool(os.getenv("AWS_ACCESS_KEY_ID") and os.getenv("S3_BUCKET_NAME"))

    # Upload Constraints
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # Optional: Limits max file upload size (e.g., 16MB)
    ALLOWED_EXTENSIONS = {"pdf", "epub", "txt"}