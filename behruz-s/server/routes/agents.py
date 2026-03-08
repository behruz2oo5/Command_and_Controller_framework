"""
C2 Framework - Agent Routes
Agent registration, heartbeat, and management
"""
from flask import Blueprint, request, jsonify, g
from datetime import datetime, timedelta
import json
import sys
import os

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from models import get_session, close_session, Agent, Command, Log
from utils import token_required, teacher_required, admin_required, AESCipher
from config import config
from extensions import socketio

agents_bp = Blueprint('agents', __name__, url_prefix='/api/agents')

# Encryption for agent communication
cipher = AESCipher(config.AES_KEY)


@agents_bp.route('/register', methods=['POST'])
def register_agent():
    """
    Agent registration endpoint (called by agent on first connect)
    
    Expects encrypted JSON with system info
    """
    data = request.get_json()
    
    if not data:
        return jsonify({'error': 'No data provided'}), 400
    
    # Try to decrypt if encrypted
    try:
        if 'encrypted' in data:
            decrypted = cipher.decrypt(data['encrypted'])
            agent_data = json.loads(decrypted)
        else:
            agent_data = data
    except Exception as e:
        return jsonify({'error': f'Decryption failed: {str(e)}'}), 400
        
    # Get agent_id from JSON payload or fallback to header
    agent_id = agent_data.get('agent_id') or request.headers.get('X-Agent-ID')
    if not agent_id:
        return jsonify({'error': 'No agent_id provided in payload or header'}), 400
    
    session = get_session()
    try:
        # Check if agent already exists
        existing = session.query(Agent).filter_by(
            agent_id=agent_id
        ).first()
        
        if existing:
            # Update existing agent
            existing.hostname = agent_data.get('hostname')
            existing.username = agent_data.get('username')
            existing.os_type = agent_data.get('os_type')
            existing.os_version = agent_data.get('os_version')
            existing.architecture = agent_data.get('architecture')
            existing.internal_ip = agent_data.get('internal_ip')
            existing.external_ip = request.remote_addr
            existing.mac_address = agent_data.get('mac_address')
            existing.status = 'online'
            existing.last_seen = datetime.utcnow()
            existing.system_info = agent_data.get('system_info')
            
            session.commit()
            agent = existing
        else:
            # Create new agent
            agent = Agent(
                agent_id=agent_id,
                hostname=agent_data.get('hostname'),
                username=agent_data.get('username'),
                os_type=agent_data.get('os_type'),
                os_version=agent_data.get('os_version'),
                architecture=agent_data.get('architecture'),
                internal_ip=agent_data.get('internal_ip'),
                external_ip=request.remote_addr,
                mac_address=agent_data.get('mac_address'),
                status='online',
                system_info=agent_data.get('system_info')
            )
            session.add(agent)
            session.commit()
        
        # Log the connection
        log = Log(
            agent_id=agent.id,
            action_type='connection',
            action='Agent connected',
            result='success',
            ip_address=request.remote_addr
        )
        session.add(log)
        session.commit()
        
        # Emit update to dashboard
        try:
            agents = session.query(Agent).all()
            socketio.emit('agents_update', {'agents': [a.to_dict() for a in agents]})
        except Exception as e:
            pass  # Don't fail request if socket emission fails
        
        # Return encrypted response
        response = {
            'success': True,
            'agent_id': agent.agent_id,
            'heartbeat_interval': config.HEARTBEAT_INTERVAL
        }
        
        encrypted_response = cipher.encrypt(json.dumps(response))
        return jsonify({'encrypted': encrypted_response})
        
    finally:
        close_session(session)


@agents_bp.route('/heartbeat', methods=['POST'])
def heartbeat():
    """
    Agent heartbeat endpoint
    Updates last_seen and returns pending commands
    """
    data = request.get_json()
    
    if not data:
        return jsonify({'error': 'No data provided'}), 400
    
    try:
        if 'encrypted' in data:
            decrypted = cipher.decrypt(data['encrypted'])
            heartbeat_data = json.loads(decrypted)
        else:
            heartbeat_data = data
    except Exception as e:
        return jsonify({'error': f'Decryption failed: {str(e)}'}), 400
    
    agent_id = heartbeat_data.get('agent_id') or request.headers.get('X-Agent-ID')
    
    if not agent_id:
        return jsonify({'error': 'Agent ID required'}), 400
    
    session = get_session()
    try:
        agent = session.query(Agent).filter_by(agent_id=agent_id).first()
        
        if not agent:
            # Force agent to re-register if it's missing from DB
            return jsonify({'action': 'reregister', 'error': 'Agent not found'}), 404
        
        # Update status
        was_offline = agent.status != 'online'
        agent.status = 'online'
        agent.last_seen = datetime.utcnow()
        
        # Get pending commands
        pending_commands = session.query(Command).filter_by(
            agent_id=agent.id,
            status='pending'
        ).all()
        
        commands_list = []
        for cmd in pending_commands:
            cmd.status = 'running'
            commands_list.append({
                'id': cmd.id,
                'command': cmd.command
            })
        
        session.commit()
        
        # If agent came back online, notify dashboard
        if was_offline:
            try:
                agents = session.query(Agent).all()
                socketio.emit('agents_update', {'agents': [a.to_dict() for a in agents]})
            except Exception:
                pass
        
        response = {
            'success': True,
            'commands': commands_list
        }
        
        encrypted_response = cipher.encrypt(json.dumps(response))
        return jsonify({'encrypted': encrypted_response})
        
    finally:
        close_session(session)


@agents_bp.route('/result', methods=['POST'])
def command_result():
    """
    Receive command execution result from agent
    """
    data = request.get_json()
    
    if not data:
        return jsonify({'error': 'No data provided'}), 400
    
    try:
        if 'encrypted' in data:
            decrypted = cipher.decrypt(data['encrypted'])
            result_data = json.loads(decrypted)
        else:
            result_data = data
    except Exception as e:
        return jsonify({'error': f'Decryption failed: {str(e)}'}), 400
    
    command_id = result_data.get('command_id')
    result = result_data.get('result')
    status = result_data.get('status', 'completed')
    
    session = get_session()
    try:
        command = session.query(Command).filter_by(id=command_id).first()
        
        if command:
            command.result = result
            command.status = status
            command.completed_at = datetime.utcnow()
            session.commit()
            
            # Emit result to dashboard
            try:
                # We need agent_id to route this correctly on frontend
                agent = session.query(Agent).get(command.agent_id)
                socketio.emit('command_result', {
                    'command_id': command.id,
                    'agent_id': agent.agent_id if agent else None,
                    'command': command.command,
                    'result': result,
                    'status': status
                })
                
                # Log completion
                duration = 0
                if command.completed_at and command.created_at:
                    duration = int((command.completed_at - command.created_at).total_seconds() * 1000)
                
                # Determine action type based on command content (heuristic)
                cmd_str = command.command
                action_type = 'command_result'
                if '"type": "file_' in cmd_str: # JSON command
                    try:
                        cmd_json = json.loads(cmd_str)
                        action_type = cmd_json.get('type', 'command_result')
                    except:
                        pass
                
                log = Log(
                    agent_id=command.agent_id,
                    action_type=action_type,
                    action=f'Command completed: {status}',
                    details=f"Result: {result[:200]}...", # Truncate for log view
                    result=status,
                    duration_ms=duration
                )
                session.add(log)
                session.commit()
                
            except Exception as e:
                print(f"Socket/Log failed: {e}")
        
        response = {'success': True}
        encrypted_response = cipher.encrypt(json.dumps(response))
        return jsonify({'encrypted': encrypted_response})
        
    finally:
        close_session(session)


# Dashboard API endpoints (require authentication)

@agents_bp.route('/commands/<int:command_id>/status', methods=['GET'])
@token_required
def get_command_status(command_id):
    """Get the status and result of a queued command (for polling)."""
    session = get_session()
    try:
        command = session.query(Command).filter_by(id=command_id).first()
        if not command:
            return jsonify({'error': 'Command not found'}), 404

        return jsonify({
            'success': True,
            'command_id': command.id,
            'status': command.status,
            'command': command.command,
            'result': command.result,
        })
    finally:
        close_session(session)

@agents_bp.route('', methods=['GET'])
@token_required
def list_agents():
    """List all agents with optional filtering"""
    session = get_session()
    try:
        # Update offline status for agents not seen recently
        timeout = datetime.utcnow() - timedelta(seconds=config.AGENT_TIMEOUT)
        session.query(Agent).filter(
            Agent.last_seen < timeout,
            Agent.status == 'online'
        ).update({'status': 'offline'})
        session.commit()
        
        # Apply filters
        query = session.query(Agent)
        
        status = request.args.get('status')
        if status:
            query = query.filter_by(status=status)
        
        os_type = request.args.get('os_type')
        if os_type:
            query = query.filter_by(os_type=os_type)
        
        search = request.args.get('search')
        if search:
            query = query.filter(
                (Agent.hostname.ilike(f'%{search}%')) |
                (Agent.username.ilike(f'%{search}%')) |
                (Agent.internal_ip.ilike(f'%{search}%'))
            )
        
        agents = query.order_by(Agent.last_seen.desc()).all()
        
        return jsonify({
            'success': True,
            'agents': [a.to_dict() for a in agents],
            'total': len(agents)
        })
        
    finally:
        close_session(session)


@agents_bp.route('/<agent_id>', methods=['GET'])
@token_required
def get_agent(agent_id):
    """Get detailed agent information"""
    session = get_session()
    try:
        agent = session.query(Agent).filter_by(agent_id=agent_id).first()
        
        if not agent:
            return jsonify({'error': 'Agent not found'}), 404
        
        return jsonify({
            'success': True,
            'agent': agent.to_dict()
        })
        
    finally:
        close_session(session)


@agents_bp.route('/<agent_id>', methods=['DELETE'])
@admin_required
def delete_agent(agent_id):
    """Delete an agent (admin only)"""
    session = get_session()
    try:
        agent = session.query(Agent).filter_by(agent_id=agent_id).first()
        
        if not agent:
            return jsonify({'error': 'Agent not found'}), 404
        
        # Log deletion
        log = Log(
            agent_id=agent.id,
            user_id=g.current_user['user_id'],
            action_type='delete',
            action=f'Agent {agent.hostname} deleted',
            result='success',
            ip_address=request.remote_addr
        )
        session.add(log)
        
        session.delete(agent)
        session.commit()
        
        return jsonify({
            'success': True,
            'message': 'Agent deleted'
        })
        
    finally:
        close_session(session)


@agents_bp.route('/<agent_id>/command', methods=['POST'])
@teacher_required
def send_command(agent_id):
    """Send command to agent (teacher/admin only)"""
    data = request.get_json()
    
    if not data or 'command' not in data:
        return jsonify({'error': 'Command required'}), 400
    
    session = get_session()
    try:
        agent = session.query(Agent).filter_by(agent_id=agent_id).first()
        
        if not agent:
            return jsonify({'error': 'Agent not found'}), 404
        
        # Create command record
        command = Command(
            agent_id=agent.id,
            command=data['command'],
            status='pending'
        )
        session.add(command)
        
        # Log command
        log = Log(
            agent_id=agent.id,
            user_id=g.current_user['user_id'],
            action_type='command',
            action=f'Command sent: {data["command"][:50]}...',
            details=data['command'],
            result='pending',
            ip_address=request.remote_addr
        )
        session.add(log)
        
        session.commit()
        
        return jsonify({
            'success': True,
            'command_id': command.id,
            'message': 'Command queued'
        })
        
    finally:
        close_session(session)


@agents_bp.route('/<agent_id>/commands', methods=['GET'])
@token_required
def get_commands(agent_id):
    """Get command history for an agent"""
    session = get_session()
    try:
        agent = session.query(Agent).filter_by(agent_id=agent_id).first()
        
        if not agent:
            return jsonify({'error': 'Agent not found'}), 404
        
        limit = request.args.get('limit', 50, type=int)
        commands = session.query(Command).filter_by(
            agent_id=agent.id
        ).order_by(Command.created_at.desc()).limit(limit).all()
        
        return jsonify({
            'success': True,
            'commands': [c.to_dict() for c in commands]
        })
        
    finally:
        close_session(session)


# GeoIP cache to avoid repeated lookups
geo_cache = {}


@agents_bp.route('/geo', methods=['GET'])
@token_required
def get_agent_locations():
    """Get geographic locations of all agents based on their external IP"""
    import urllib.request
    import urllib.error
    
    session = get_session()
    try:
        agents = session.query(Agent).all()
        locations = []
        
        for agent in agents:
            ip = agent.external_ip
            
            # Skip private/local IPs
            if not ip or ip.startswith(('10.', '172.', '192.168.', '127.', 'localhost')):
                # For demo purposes, assign a random location for private IPs
                import random
                lat = random.uniform(-60, 70)
                lon = random.uniform(-180, 180)
                locations.append({
                    'agent_id': agent.agent_id,
                    'hostname': agent.hostname,
                    'username': agent.username,
                    'ip': ip or 'Unknown',
                    'status': agent.status,
                    'os_type': agent.os_type,
                    'lat': lat,
                    'lon': lon,
                    'country': 'Private Network',
                    'city': 'Local'
                })
                continue
            
            # Check cache
            if ip in geo_cache:
                geo_data = geo_cache[ip]
            else:
                # Query ip-api.com (free, no API key needed)
                try:
                    url = f'http://ip-api.com/json/{ip}?fields=status,country,city,lat,lon'
                    req = urllib.request.Request(url, headers={'User-Agent': 'C2Framework/1.0'})
                    with urllib.request.urlopen(req, timeout=5) as response:
                        geo_data = json.loads(response.read().decode())
                        if geo_data.get('status') == 'success':
                            geo_cache[ip] = geo_data
                        else:
                            geo_data = {'lat': 0, 'lon': 0, 'country': 'Unknown', 'city': 'Unknown'}
                except Exception:
                    geo_data = {'lat': 0, 'lon': 0, 'country': 'Unknown', 'city': 'Unknown'}
            
            locations.append({
                'agent_id': agent.agent_id,
                'hostname': agent.hostname,
                'username': agent.username,
                'ip': ip,
                'status': agent.status,
                'os_type': agent.os_type,
                'lat': geo_data.get('lat', 0),
                'lon': geo_data.get('lon', 0),
                'country': geo_data.get('country', 'Unknown'),
                'city': geo_data.get('city', 'Unknown')
            })
        
        return jsonify({
            'success': True,
            'locations': locations
        })
        
    finally:
        close_session(session)
