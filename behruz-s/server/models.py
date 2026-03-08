"""
C2 Framework - Database Models
Uses raw SQLAlchemy (not Flask-SQLAlchemy) with session helpers.
"""
import uuid
from datetime import datetime

from sqlalchemy import (
    create_engine, Column, Integer, String, Text, Float,
    DateTime, Boolean, ForeignKey
)
from sqlalchemy.orm import declarative_base, sessionmaker, relationship

Base = declarative_base()
_engine = None
_SessionFactory = None


def generate_uuid():
    return str(uuid.uuid4())


# ---------------------------------------------------------------------------
# Session helpers
# ---------------------------------------------------------------------------

def init_db(database_uri):
    """Create the engine, session factory, and all tables."""
    global _engine, _SessionFactory
    _engine = create_engine(database_uri, echo=False)
    _SessionFactory = sessionmaker(bind=_engine)
    Base.metadata.create_all(_engine)


def get_session():
    """Return a new database session."""
    return _SessionFactory()


def close_session(session):
    """Safely close a database session."""
    try:
        session.close()
    except Exception:
        pass


# ---------------------------------------------------------------------------
# Models
# ---------------------------------------------------------------------------

class User(Base):
    __tablename__ = 'users'

    id = Column(Integer, primary_key=True, autoincrement=True)
    username = Column(String(50), unique=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    email = Column(String(100), unique=True)
    role = Column(String(20), default='student')
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    last_login = Column(DateTime)

    logs = relationship('Log', back_populates='user')

    def to_dict(self):
        return {
            'id': self.id,
            'username': self.username,
            'email': self.email,
            'role': self.role,
            'is_active': self.is_active,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'last_login': self.last_login.isoformat() if self.last_login else None,
        }


class Agent(Base):
    __tablename__ = 'agents'

    id = Column(Integer, primary_key=True, autoincrement=True)
    agent_id = Column(String(64), unique=True, nullable=False)
    hostname = Column(String(255))
    username = Column(String(255))
    os_type = Column(String(100))
    os_version = Column(String(100))
    architecture = Column(String(50))
    internal_ip = Column(String(45))
    external_ip = Column(String(45))
    mac_address = Column(String(17))
    system_info = Column(Text)
    status = Column(String(20), default='online')
    first_seen = Column(DateTime, default=datetime.utcnow)
    last_seen = Column(DateTime, default=datetime.utcnow)

    commands = relationship('Command', back_populates='agent', cascade='all, delete-orphan')
    logs = relationship('Log', back_populates='agent', cascade='all, delete-orphan')
    file_transfers = relationship('FileTransfer', back_populates='agent', cascade='all, delete-orphan')

    def to_dict(self):
        return {
            'id': self.id,
            'agent_id': self.agent_id,
            'hostname': self.hostname,
            'username': self.username,
            'os_type': self.os_type,
            'os_version': self.os_version,
            'architecture': self.architecture,
            'internal_ip': self.internal_ip,
            'external_ip': self.external_ip,
            'mac_address': self.mac_address,
            'system_info': self.system_info,
            'status': self.status,
            'first_seen': self.first_seen.isoformat() if self.first_seen else None,
            'last_seen': self.last_seen.isoformat() if self.last_seen else None,
        }


class Command(Base):
    __tablename__ = 'commands'

    id = Column(Integer, primary_key=True, autoincrement=True)
    agent_id = Column(Integer, ForeignKey('agents.id'), nullable=False)
    command = Column(Text, nullable=False)
    status = Column(String(20), default='pending')
    result = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)
    completed_at = Column(DateTime)

    agent = relationship('Agent', back_populates='commands')

    def to_dict(self):
        return {
            'id': self.id,
            'agent_id': self.agent_id,
            'command': self.command,
            'status': self.status,
            'result': self.result,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'completed_at': self.completed_at.isoformat() if self.completed_at else None,
        }


class Log(Base):
    __tablename__ = 'logs'

    id = Column(Integer, primary_key=True, autoincrement=True)
    timestamp = Column(DateTime, default=datetime.utcnow)
    agent_id = Column(Integer, ForeignKey('agents.id'))
    user_id = Column(Integer, ForeignKey('users.id'))
    action_type = Column(String(50))
    action = Column(String(255))
    details = Column(Text)
    result = Column(String(50))
    ip_address = Column(String(45))
    duration_ms = Column(Integer)

    agent = relationship('Agent', back_populates='logs')
    user = relationship('User', back_populates='logs')

    def to_dict(self):
        return {
            'id': self.id,
            'timestamp': self.timestamp.isoformat() if self.timestamp else None,
            'agent_id': self.agent_id,
            'user_id': self.user_id,
            'action_type': self.action_type,
            'action': self.action,
            'details': self.details,
            'result': self.result,
            'ip_address': self.ip_address,
            'duration_ms': self.duration_ms,
        }


class FileTransfer(Base):
    __tablename__ = 'file_transfers'

    id = Column(Integer, primary_key=True, autoincrement=True)
    agent_id = Column(Integer, ForeignKey('agents.id'), nullable=False)
    filename = Column(String(255))
    filepath = Column(Text)
    size_bytes = Column(Integer)
    direction = Column(String(20))   # 'upload' or 'download'
    status = Column(String(20), default='pending')
    created_at = Column(DateTime, default=datetime.utcnow)
    completed_at = Column(DateTime)

    agent = relationship('Agent', back_populates='file_transfers')

    def to_dict(self):
        return {
            'id': self.id,
            'agent_id': self.agent_id,
            'filename': self.filename,
            'filepath': self.filepath,
            'size_bytes': self.size_bytes,
            'direction': self.direction,
            'status': self.status,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'completed_at': self.completed_at.isoformat() if self.completed_at else None,
        }
