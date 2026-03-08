"""
C2 Framework - Main Application
Educational Purpose Only

⚠️ WARNING: This software is for educational purposes only.
Using this on systems without explicit authorization is illegal.
"""
import os
import sys
import logging
from datetime import datetime

from flask import Flask, jsonify, send_from_directory
from flask_cors import CORS
from flask_socketio import SocketIO, emit
from extensions import socketio

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config import config
from models import init_db, get_session, close_session, User, Agent
from utils import init_auth, hash_password
from routes import auth_bp, agents_bp, files_bp, payload_bp, logs_bp

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger('C2-Server')

# Create Flask app
app = Flask(__name__, 
            static_folder='../frontend',
            static_url_path='')

# Configuration
app.config['SECRET_KEY'] = config.SECRET_KEY
app.config['MAX_CONTENT_LENGTH'] = config.MAX_CONTENT_LENGTH

# Enable CORS and expose Content-Disposition for file downloads
CORS(app, resources={r"/api/*": {"origins": "*", "expose_headers": ["Content-Disposition"]}})

# Initialize SocketIO for real-time updates
socketio.init_app(app, cors_allowed_origins="*", async_mode='eventlet')

# Initialize authentication
init_auth(config.SECRET_KEY, config.JWT_EXPIRATION_HOURS)

# Initialize database
db_dir = os.path.dirname(config.DATABASE_PATH)
if not os.path.exists(db_dir):
    os.makedirs(db_dir)

init_db(config.SQLALCHEMY_DATABASE_URI)
logger.info(f"Database initialized at {config.DATABASE_PATH}")

# Create default admin user if not exists
def create_default_admin():
    session = get_session()
    try:
        admin = session.query(User).filter_by(username='admin').first()
        if not admin:
            admin = User(
                username='admin',
                email='admin@c2framework.local',
                password_hash=hash_password('admin123'),
                role='admin'
            )
            session.add(admin)
            session.commit()
            logger.info("Default admin user created (username: admin, password: admin123)")
    finally:
        close_session(session)

create_default_admin()

# Register blueprints
app.register_blueprint(auth_bp)
app.register_blueprint(agents_bp)
app.register_blueprint(files_bp)
app.register_blueprint(payload_bp)
app.register_blueprint(logs_bp)


# Static file serving (frontend)
@app.route('/')
def serve_frontend():
    """Serve the frontend application"""
    return send_from_directory(app.static_folder, 'index.html')


@app.route('/<path:path>')
def serve_static(path):
    """Serve static files"""
    if os.path.exists(os.path.join(app.static_folder, path)):
        return send_from_directory(app.static_folder, path)
    return send_from_directory(app.static_folder, 'index.html')


# Health check endpoint
@app.route('/api/health')
def health_check():
    """Server health check"""
    return jsonify({
        'status': 'healthy',
        'timestamp': datetime.utcnow().isoformat(),
        'version': '1.0.0'
    })


# Server stats endpoint
@app.route('/api/stats')
def get_stats():
    """Get server statistics"""
    from datetime import timedelta
    session = get_session()
    try:
        now = datetime.utcnow()
        timeout = now - timedelta(seconds=config.AGENT_TIMEOUT)
        
        # Update offline agents
        session.query(Agent).filter(
            Agent.last_seen < timeout,
            Agent.status == 'online'
        ).update({'status': 'offline'})
        session.commit()
        
        total_agents = session.query(Agent).count()
        online_agents = session.query(Agent).filter_by(status='online').count()
        
        return jsonify({
            'success': True,
            'stats': {
                'total_agents': total_agents,
                'online_agents': online_agents,
                'offline_agents': total_agents - online_agents,
                'server_time': now.isoformat()
            }
        })
    finally:
        close_session(session)


# Error handlers
@app.errorhandler(404)
def not_found(e):
    return jsonify({'error': 'Not found'}), 404


@app.errorhandler(500)
def server_error(e):
    logger.error(f"Server error: {e}")
    return jsonify({'error': 'Internal server error'}), 500


# WebSocket events
@socketio.on('connect')
def handle_connect():
    """Handle WebSocket connection"""
    logger.info("Client connected via WebSocket")
    emit('connected', {'status': 'connected'})


@socketio.on('disconnect')
def handle_disconnect():
    """Handle WebSocket disconnection"""
    logger.info("Client disconnected from WebSocket")


@socketio.on('subscribe_agents')
def handle_subscribe_agents():
    """Subscribe to agent updates"""
    # Send current agent list
    session = get_session()
    try:
        agents = session.query(Agent).all()
        emit('agents_update', {'agents': [a.to_dict() for a in agents]})
    finally:
        close_session(session)


def broadcast_agent_update():
    """Broadcast agent updates to all connected clients"""
    session = get_session()
    try:
        agents = session.query(Agent).all()
        socketio.emit('agents_update', {'agents': [a.to_dict() for a in agents]})
    finally:
        close_session(session)


# Banner
BANNER = """
+===============================================================+
|                                                               |
|      _____ ___     ______ _____            __  __ ______      |
|     / ____|__ \\   |  ____|  __ \\     /\\   |  \\/  |  ____|     |
|    | |       ) |  | |__  | |__) |   /  \\  | \\  / | |__        |
|    | |      / /   |  __| |  _  /   / /\\ \\ | |\\/| |  __|       |
|    | |____ / /_   | |    | | \\ \\  / ____ \\| |  | | |____      |
|     \\_____|____|  |_|    |_|  \\_\\/_/    \\_\\_|  |_|______|     |
|                                                               |
|              C2 Framework - Educational Purpose               |
|                                                               |
+===============================================================+

  WARNING: For educational use only. Unauthorized access is illegal.

"""


if __name__ == '__main__':
    print(BANNER)
    logger.info(f"Starting C2 Server on {config.HOST}:{config.PORT}")
    logger.info(f"Dashboard available at http://localhost:{config.PORT}")
    logger.info("Default login: admin / admin123")
    
    # Run with SocketIO
    socketio.run(
        app,
        host=config.HOST,
        port=config.PORT,
        debug=config.DEBUG
    )
