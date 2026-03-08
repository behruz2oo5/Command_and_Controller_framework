"""
C2 Framework - Authentication Utilities
JWT token management and password hashing
"""
import jwt
import bcrypt
from datetime import datetime, timedelta
from functools import wraps
from flask import request, jsonify, g

# Will be set from app config
SECRET_KEY = None
JWT_EXPIRATION_HOURS = 24


def init_auth(secret_key: str, expiration_hours: int = 24):
    """Initialize auth module with secret key"""
    global SECRET_KEY, JWT_EXPIRATION_HOURS
    SECRET_KEY = secret_key
    JWT_EXPIRATION_HOURS = expiration_hours


def hash_password(password: str) -> str:
    """
    Hash password using bcrypt
    
    Args:
        password: Plain text password
        
    Returns:
        Hashed password string
    """
    salt = bcrypt.gensalt(rounds=12)
    hashed = bcrypt.hashpw(password.encode('utf-8'), salt)
    return hashed.decode('utf-8')


def verify_password(password: str, hashed: str) -> bool:
    """
    Verify password against hash
    
    Args:
        password: Plain text password to check
        hashed: Stored password hash
        
    Returns:
        True if password matches
    """
    try:
        return bcrypt.checkpw(password.encode('utf-8'), hashed.encode('utf-8'))
    except Exception:
        return False


def generate_token(user_id: int, username: str, role: str, remember_me: bool = False) -> str:
    """
    Generate JWT token for authenticated user
    
    Args:
        user_id: User's database ID
        username: Username
        role: User role (admin/teacher/student)
        remember_me: If True, extend token expiration to 30 days
        
    Returns:
        JWT token string
    """
    # If "Remember me" is checked, token never expires (no 'exp' claim)
    # Otherwise, use standard expiration
    payload = {
        'user_id': user_id,
        'username': username,
        'role': role,
        'iat': datetime.utcnow()
    }
    
    if not remember_me:
        payload['exp'] = datetime.utcnow() + timedelta(hours=JWT_EXPIRATION_HOURS)
    
    return jwt.encode(payload, SECRET_KEY, algorithm='HS256')


def decode_token(token: str) -> dict:
    """
    Decode and verify JWT token
    
    Args:
        token: JWT token string
        
    Returns:
        Decoded payload dict
        
    Raises:
        jwt.ExpiredSignatureError: Token expired
        jwt.InvalidTokenError: Invalid token
    """
    return jwt.decode(token, SECRET_KEY, algorithms=['HS256'])


def token_required(f):
    """Decorator to require valid JWT token"""
    @wraps(f)
    def decorated(*args, **kwargs):
        token = None
        
        # Check Authorization header
        auth_header = request.headers.get('Authorization')
        if auth_header and auth_header.startswith('Bearer '):
            token = auth_header.split(' ')[1]
        
        if not token:
            return jsonify({'error': 'Token is missing'}), 401
        
        try:
            payload = decode_token(token)
            g.current_user = payload
        except jwt.ExpiredSignatureError:
            return jsonify({'error': 'Token has expired'}), 401
        except jwt.InvalidTokenError:
            return jsonify({'error': 'Invalid token'}), 401
        
        return f(*args, **kwargs)
    
    return decorated


def admin_required(f):
    """Decorator to require admin role"""
    @wraps(f)
    @token_required
    def decorated(*args, **kwargs):
        if g.current_user.get('role') != 'admin':
            return jsonify({'error': 'Admin access required'}), 403
        return f(*args, **kwargs)
    
    return decorated


def role_required(*roles):
    """Decorator factory to require specific roles"""
    def decorator(f):
        @wraps(f)
        @token_required
        def decorated(*args, **kwargs):
            user_role = g.current_user.get('role')
            if user_role not in roles:
                return jsonify({'error': f'Access denied. Required roles: {roles}'}), 403
            return f(*args, **kwargs)
        return decorated
    return decorator


def teacher_required(f):
    """Decorator to require teacher or admin role (monitoring and control)"""
    @wraps(f)
    @token_required
    def decorated(*args, **kwargs):
        user_role = g.current_user.get('role')
        if user_role not in ('admin', 'teacher'):
            return jsonify({'error': 'Teacher or admin access required'}), 403
        return f(*args, **kwargs)
    
    return decorated


# Role Permissions Reference:
# ---------------------------
# admin:   Full access - user management, all agents, all commands, all logs, payload generation
# teacher: Monitoring and control - view agents, send commands, view logs, payload generation
# student: Limited access - view agents (read-only), view own logs only
