"""
C2 Framework - Server Configuration
Educational Purpose Only
"""
import os
import secrets

class Config:
    """Base configuration"""
    # Server settings
    HOST = os.getenv('C2_HOST', '0.0.0.0')
    PORT = int(os.getenv('C2_PORT', 5000))
    DEBUG = os.getenv('C2_DEBUG', 'False').lower() == 'true'
    
    # Security
    SECRET_KEY = 'a599cd9ed9a303c91a7c14a6ec3d8128cffc3f62990cb61931ba50017bf556e2'
    JWT_EXPIRATION_HOURS = 24
    
    # Database Configuration
    # Set C2_DB_TYPE to 'mysql' to use MySQL, default is 'sqlite'
    DB_TYPE = os.getenv('C2_DB_TYPE', 'sqlite').lower()
    
    # SQLite settings (default)
    DATABASE_PATH = os.path.join(os.path.dirname(__file__), 'database', 'c2.db')
    
    # MySQL settings (used when C2_DB_TYPE=mysql)
    MYSQL_HOST = os.getenv('C2_DB_HOST', 'localhost')
    MYSQL_PORT = int(os.getenv('C2_DB_PORT', 3306))
    MYSQL_USER = os.getenv('C2_DB_USER', 'c2_user')
    MYSQL_PASSWORD = os.getenv('C2_DB_PASSWORD', 'c2_password')
    MYSQL_DATABASE = os.getenv('C2_DB_NAME', 'c2_framework')
    
    @property
    def SQLALCHEMY_DATABASE_URI(self):
        if self.DB_TYPE == 'mysql':
            return f'mysql+pymysql://{self.MYSQL_USER}:{self.MYSQL_PASSWORD}@{self.MYSQL_HOST}:{self.MYSQL_PORT}/{self.MYSQL_DATABASE}'
        else:
            return f'sqlite:///{self.DATABASE_PATH}'
    
    # Encryption
    AES_KEY = '667ff1ed9e1e7926079284dcc92ea794'
    
    # File storage
    UPLOAD_FOLDER = os.path.join(os.path.dirname(__file__), 'uploads')
    MAX_CONTENT_LENGTH = 100 * 1024 * 1024  # 100MB max file size
    
    # Agent settings
    HEARTBEAT_INTERVAL = 30  # seconds
    AGENT_TIMEOUT = 60  # seconds until marked offline

class DevelopmentConfig(Config):
    """Development configuration"""
    DEBUG = True

class ProductionConfig(Config):
    """Production configuration"""
    DEBUG = False

# Current config
config = DevelopmentConfig()
