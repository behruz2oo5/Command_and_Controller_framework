"""
C2 Framework - Authentication Routes
Login, registration, and user management
"""
from flask import Blueprint, request, jsonify, g
from datetime import datetime
import time
import sys
import os

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from models import get_session, close_session, User
from utils import (
    hash_password, verify_password, generate_token,
    token_required, admin_required, safe_log_event
)

import re

def validate_password_strength(password):
    """
    Validate password strength according to security requirements.
    Returns error message if password is weak, None if password is strong.
    
    Requirements:
    - Minimum 8 characters
    - At least one uppercase letter
    - At least one lowercase letter
    - At least one digit
    - At least one special character
    """
    if len(password) < 8:
        return 'Password must be at least 8 characters'
    
    if not re.search(r'[A-Z]', password):
        return 'Password must contain at least one uppercase letter'
    
    if not re.search(r'[a-z]', password):
        return 'Password must contain at least one lowercase letter'
    
    if not re.search(r'\d', password):
        return 'Password must contain at least one digit'
    
    if not re.search(r'[!@#$%^&*(),.?":{}|<>_\-+=\[\]\\;\'`~]', password):
        return 'Password must contain at least one special character (!@#$%^&*(),.?":{}|<>)'
    
    return None  # Password is strong

auth_bp = Blueprint('auth', __name__, url_prefix='/api/auth')


@auth_bp.route('/login', methods=['POST'])
def login():
    """
    User login endpoint
    
    Request body:
        username: str
        password: str
        
    Returns:
        JWT token and user info
    """
    t0 = time.monotonic()
    data = request.get_json()
    
    if not data:
        safe_log_event(
            action_type='login',
            action='Login failed',
            result='failure',
            details='reason=no_data',
            duration_ms=int((time.monotonic() - t0) * 1000),
        )
        return jsonify({'error': 'No data provided'}), 400
    
    username = data.get('username')
    password = data.get('password')
    remember_me = data.get('remember_me', False)
    
    if not username or not password:
        safe_log_event(
            action_type='login',
            action='Login failed',
            result='failure',
            details='reason=missing_username_or_password',
            duration_ms=int((time.monotonic() - t0) * 1000),
        )
        return jsonify({'error': 'Username and password required'}), 400
    
    session = get_session()
    try:
        user = session.query(User).filter_by(username=username).first()
        
        if not user or not verify_password(password, user.password_hash):
            safe_log_event(
                action_type='login',
                action='Login failed',
                result='failure',
                details=f"username={username}; reason=invalid_credentials",
                duration_ms=int((time.monotonic() - t0) * 1000),
            )
            return jsonify({'error': 'Invalid credentials'}), 401
        
        if not user.is_active:
            safe_log_event(
                action_type='login',
                action='Login failed',
                result='failure',
                user_id=user.id,
                details=f"username={username}; reason=account_disabled",
                duration_ms=int((time.monotonic() - t0) * 1000),
            )
            return jsonify({'error': 'Account is disabled'}), 403
        
        # Update last login
        user.last_login = datetime.utcnow()
        session.commit()
        
        # Generate token (extended expiration if remember_me is True)
        token = generate_token(user.id, user.username, user.role, remember_me)

        safe_log_event(
            action_type='login',
            action='User logged in',
            result='success',
            user_id=user.id,
            details=f"username={user.username}; role={user.role}; remember_me={bool(remember_me)}",
            duration_ms=int((time.monotonic() - t0) * 1000),
        )
        
        return jsonify({
            'success': True,
            'token': token,
            'user': user.to_dict()
        })
        
    finally:
        close_session(session)


@auth_bp.route('/register', methods=['POST'])
def register():
    """
    User registration endpoint
    
    Request body:
        username: str
        email: str
        password: str
        role: str (optional, default: student)
    """
    t0 = time.monotonic()
    data = request.get_json()
    
    if not data:
        safe_log_event(
            action_type='register',
            action='Registration failed',
            result='failure',
            details='reason=no_data',
            duration_ms=int((time.monotonic() - t0) * 1000),
        )
        return jsonify({'error': 'No data provided'}), 400
    
    username = data.get('username')
    email = data.get('email')
    password = data.get('password')
    # Force role to student for public registration
    role = 'student'
    
    # Validation
    if not username or not email or not password:
        safe_log_event(
            action_type='register',
            action='Registration failed',
            result='failure',
            details='reason=missing_required_fields',
            duration_ms=int((time.monotonic() - t0) * 1000),
        )
        return jsonify({'error': 'Username, email, and password required'}), 400
    
    # Password strength validation
    password_errors = validate_password_strength(password)
    if password_errors:
        safe_log_event(
            action_type='register',
            action='Registration failed',
            result='failure',
            details=f"username={username}; email={email}; reason=weak_password",
            duration_ms=int((time.monotonic() - t0) * 1000),
        )
        return jsonify({'error': password_errors}), 400
    
    session = get_session()
    try:
        # Check existing user
        if session.query(User).filter_by(username=username).first():
            safe_log_event(
                action_type='register',
                action='Registration failed',
                result='failure',
                details=f"username={username}; email={email}; reason=username_exists",
                duration_ms=int((time.monotonic() - t0) * 1000),
            )
            return jsonify({'error': 'Username already exists'}), 409
        
        if session.query(User).filter_by(email=email).first():
            safe_log_event(
                action_type='register',
                action='Registration failed',
                result='failure',
                details=f"username={username}; email={email}; reason=email_exists",
                duration_ms=int((time.monotonic() - t0) * 1000),
            )
            return jsonify({'error': 'Email already exists'}), 409
        
        # Create user
        user = User(
            username=username,
            email=email,
            password_hash=hash_password(password),
            role=role
        )
        session.add(user)
        session.commit()

        safe_log_event(
            action_type='register',
            action='User registered',
            result='success',
            user_id=user.id,
            details=f"username={user.username}; email={user.email}; role={user.role}",
            duration_ms=int((time.monotonic() - t0) * 1000),
        )
        
        return jsonify({
            'success': True,
            'message': 'User registered successfully',
            'user': user.to_dict()
        }), 201
        
    finally:
        close_session(session)


@auth_bp.route('/me', methods=['GET'])
@token_required
def get_current_user():
    """Get current authenticated user info"""
    session = get_session()
    try:
        user = session.query(User).filter_by(id=g.current_user['user_id']).first()
        
        if not user:
            return jsonify({'error': 'User not found'}), 404
        
        return jsonify({
            'success': True,
            'user': user.to_dict()
        })
        
    finally:
        close_session(session)


@auth_bp.route('/logout', methods=['POST'])
@token_required
def logout():
    """Logout endpoint (client should discard token)"""
    safe_log_event(
        action_type='logout',
        action='User logged out',
        result='success',
        user_id=g.current_user.get('user_id'),
        details=f"username={g.current_user.get('username')}",
    )
    return jsonify({
        'success': True,
        'message': 'Logged out successfully'
    })


@auth_bp.route('/users', methods=['GET'])
@admin_required
def list_users():
    """List all users (admin only)"""
    session = get_session()
    try:
        users = session.query(User).all()
        return jsonify({
            'success': True,
            'users': [u.to_dict() for u in users]
        })
    finally:
        close_session(session)


@auth_bp.route('/users/<int:user_id>', methods=['DELETE'])
@admin_required
def delete_user(user_id):
    """Delete a user (admin only)"""
    session = get_session()
    try:
        user = session.query(User).filter_by(id=user_id).first()
        
        if not user:
            return jsonify({'error': 'User not found'}), 404
        
        if user.username == 'admin':
            return jsonify({'error': 'Cannot delete admin user'}), 403

        deleted_username = user.username
        deleted_user_id = user.id
        
        session.delete(user)
        session.commit()

        safe_log_event(
            action_type='user_delete',
            action='User deleted',
            result='success',
            user_id=g.current_user.get('user_id'),
            details=f"deleted_username={deleted_username}; deleted_user_id={deleted_user_id}",
        )
        
        return jsonify({
            'success': True,
            'message': 'User deleted'
        })
        
    finally:
        close_session(session)


@auth_bp.route('/change-password', methods=['POST'])
@token_required
def change_password():
    """Change password for the current user"""
    data = request.get_json()
    current_password = data.get('current_password')
    new_password = data.get('new_password')

    if not current_password or not new_password:
        return jsonify({'error': 'Current and new passwords required'}), 400

    pwd_err = validate_password_strength(new_password)
    if pwd_err:
        return jsonify({'error': pwd_err}), 400

    session = get_session()
    try:
        user = session.query(User).filter_by(id=g.current_user['user_id']).first()
        if not user:
            return jsonify({'error': 'User not found'}), 404

        if not verify_password(current_password, user.password_hash):
            return jsonify({'error': 'Current password is incorrect'}), 401

        user.password_hash = hash_password(new_password)
        session.commit()

        safe_log_event(
            action_type='password_change',
            action='Password changed',
            result='success',
            user_id=user.id,
        )

        return jsonify({'success': True, 'message': 'Password updated'})
    finally:
        close_session(session)


@auth_bp.route('/users/<int:user_id>/toggle-active', methods=['POST'])
@admin_required
def toggle_user_active(user_id):
    """Enable or disable a user (admin only)"""
    data = request.get_json()
    set_active = data.get('active', True)

    session = get_session()
    try:
        user = session.query(User).filter_by(id=user_id).first()
        if not user:
            return jsonify({'error': 'User not found'}), 404

        if user.username == 'admin':
            return jsonify({'error': 'Cannot modify admin user'}), 403

        user.is_active = set_active
        session.commit()

        safe_log_event(
            action_type='user_toggle',
            action=f"User {'enabled' if set_active else 'disabled'}",
            result='success',
            user_id=g.current_user.get('user_id'),
            details=f"target_user_id={user_id}",
        )

        return jsonify({'success': True, 'message': f"User {'enabled' if set_active else 'disabled'}"})
    finally:
        close_session(session)


# In-memory storage for password reset tokens (in production, use database or Redis)
password_reset_tokens = {}


@auth_bp.route('/forgot-password', methods=['POST'])
def forgot_password():
    """
    Request password reset
    
    Request body:
        email: str (or username)
        
    Returns:
        Reset token (for educational purposes, normally sent via email)
    """
    import secrets
    
    t0 = time.monotonic()
    data = request.get_json()
    
    if not data:
        safe_log_event(
            action_type='password_reset_request',
            action='Password reset requested',
            result='failure',
            details='reason=no_data',
            duration_ms=int((time.monotonic() - t0) * 1000),
        )
        return jsonify({'error': 'No data provided'}), 400
    
    email_or_username = data.get('email') or data.get('username')
    
    if not email_or_username:
        safe_log_event(
            action_type='password_reset_request',
            action='Password reset requested',
            result='failure',
            details='reason=missing_identifier',
            duration_ms=int((time.monotonic() - t0) * 1000),
        )
        return jsonify({'error': 'Email or username required'}), 400
    
    session = get_session()
    try:
        # Find user by email or username
        user = session.query(User).filter(
            (User.email == email_or_username) | (User.username == email_or_username)
        ).first()
        
        if not user:
            # Don't reveal if user exists
            safe_log_event(
                action_type='password_reset_request',
                action='Password reset requested',
                result='success',
                details=f"identifier={email_or_username}; user_found=False",
                duration_ms=int((time.monotonic() - t0) * 1000),
            )
            return jsonify({
                'success': True,
                'message': 'If the account exists, a reset token has been generated.'
            })
        
        # Generate reset token
        reset_token = secrets.token_urlsafe(32)
        
        # Store token with user_id and expiration (15 minutes)
        password_reset_tokens[reset_token] = {
            'user_id': user.id,
            'expires': datetime.utcnow().timestamp() + 900  # 15 minutes
        }

        safe_log_event(
            action_type='password_reset_request',
            action='Password reset requested',
            result='success',
            user_id=user.id,
            details=f"identifier={email_or_username}; user_found=True",
            duration_ms=int((time.monotonic() - t0) * 1000),
        )
        
        return jsonify({
            'success': True,
            'message': 'Password reset token generated.',
            'reset_token': reset_token,  # In production, send via email instead
            'note': 'For educational purposes, the token is returned directly. In production, this would be sent via email.'
        })
        
    finally:
        close_session(session)


@auth_bp.route('/reset-password', methods=['POST'])
def reset_password():
    """
    Reset password using token
    
    Request body:
        token: str (reset token)
        new_password: str
        
    Returns:
        Success message
    """
    t0 = time.monotonic()
    data = request.get_json()
    
    if not data:
        safe_log_event(
            action_type='password_reset',
            action='Password reset failed',
            result='failure',
            details='reason=no_data',
            duration_ms=int((time.monotonic() - t0) * 1000),
        )
        return jsonify({'error': 'No data provided'}), 400
    
    reset_token = data.get('token')
    new_password = data.get('new_password')
    
    if not reset_token or not new_password:
        safe_log_event(
            action_type='password_reset',
            action='Password reset failed',
            result='failure',
            details='reason=missing_token_or_new_password',
            duration_ms=int((time.monotonic() - t0) * 1000),
        )
        return jsonify({'error': 'Token and new password required'}), 400
    
    # Validate password strength
    password_error = validate_password_strength(new_password)
    if password_error:
        safe_log_event(
            action_type='password_reset',
            action='Password reset failed',
            result='failure',
            details='reason=weak_password',
            duration_ms=int((time.monotonic() - t0) * 1000),
        )
        return jsonify({'error': password_error}), 400
    
    # Check if token exists and is valid
    token_data = password_reset_tokens.get(reset_token)
    
    if not token_data:
        safe_log_event(
            action_type='password_reset',
            action='Password reset failed',
            result='failure',
            details='reason=invalid_or_expired_token',
            duration_ms=int((time.monotonic() - t0) * 1000),
        )
        return jsonify({'error': 'Invalid or expired reset token'}), 400
    
    if datetime.utcnow().timestamp() > token_data['expires']:
        del password_reset_tokens[reset_token]
        safe_log_event(
            action_type='password_reset',
            action='Password reset failed',
            result='failure',
            details='reason=token_expired',
            duration_ms=int((time.monotonic() - t0) * 1000),
        )
        return jsonify({'error': 'Reset token has expired'}), 400
    
    session = get_session()
    try:
        user = session.query(User).filter_by(id=token_data['user_id']).first()
        
        if not user:
            safe_log_event(
                action_type='password_reset',
                action='Password reset failed',
                result='failure',
                details='reason=user_not_found',
                duration_ms=int((time.monotonic() - t0) * 1000),
            )
            return jsonify({'error': 'User not found'}), 404
        
        # Update password
        user.password_hash = hash_password(new_password)
        session.commit()
        
        # Remove used token
        del password_reset_tokens[reset_token]

        safe_log_event(
            action_type='password_reset',
            action='Password reset',
            result='success',
            user_id=user.id,
            details=f"username={user.username}",
            duration_ms=int((time.monotonic() - t0) * 1000),
        )
        
        return jsonify({
            'success': True,
            'message': 'Password has been reset successfully. You can now login with your new password.'
        })
        
    finally:
        close_session(session)
