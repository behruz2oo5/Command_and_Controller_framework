"""Routes package init"""
from .auth import auth_bp
from .agents import agents_bp
from .files import files_bp
from .payload import payload_bp
from .logs import logs_bp

__all__ = ['auth_bp', 'agents_bp', 'files_bp', 'payload_bp', 'logs_bp']
