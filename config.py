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

    # Aiven MySQL Connection Details
    USER = os.getenv('AIVEN_DB_USER', 'avnadmin')
    PASSWORD = quote_plus(os.getenv('AIVEN_DB_PASSWORD', '')) # URL-encode special characters
    HOST = os.getenv('AIVEN_DB_HOST')
    PORT = os.getenv('AIVEN_DB_PORT', '23781')
    DB_NAME = os.getenv('AIVEN_DB_NAME', 'defaultdb')
    
    # Path to downloaded Aiven SSL Certificate
    SSL_CA_PATH = os.path.abspath('ca.pem')

    # Construct SQLAlchemy Database URI with conditional SSL
    if os.path.exists(SSL_CA_PATH):
        SQLALCHEMY_DATABASE_URI = (
            f'mysql+pymysql://{USER}:{PASSWORD}@{HOST}:{PORT}/{DB_NAME}?ssl_ca={SSL_CA_PATH}'
        )
    else:
        # Fallback URI without SSL (useful for local testing)
        SQLALCHEMY_DATABASE_URI = (
            f'mysql+pymysql://{USER}:{PASSWORD}@{HOST}:{PORT}/{DB_NAME}'
        )

    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    # Connection Pool Optimizations
    SQLALCHEMY_ENGINE_OPTIONS = {
        "pool_recycle": 280,  # Prevents Aiven from closing idle connections
        "pool_pre_ping": True  # Tests connections before running queries
    }

    # AWS S3 Configurations
    AWS_ACCESS_KEY_ID = os.getenv("AWS_ACCESS_KEY_ID")
    AWS_SECRET_ACCESS_KEY = os.getenv("AWS_SECRET_ACCESS_KEY")
    AWS_REGION = os.getenv("AWS_REGION", "us-east-1")
    S3_BUCKET_NAME = os.getenv("S3_BUCKET_NAME")

    # Upload Constraints
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # Optional: Limits max file upload size (e.g., 16MB)
    ALLOWED_EXTENSIONS = {"pdf", "epub", "txt"}