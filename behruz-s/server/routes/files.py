"""
C2 Framework - File Operation Routes
Adapted from sample project — supports browse, upload, download,
delete, rename, mkdir, screenshots via agent commands.
"""
from flask import Blueprint, request, jsonify, send_file, g, current_app
import os
import sys
import json
import uuid
import base64
from datetime import datetime

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from models import get_session, close_session, Agent, FileTransfer, Log, Command
from utils import token_required, teacher_required
from config import config

files_bp = Blueprint('files', __name__, url_prefix='/api/files')


# ─── Helper ───

def _find_agent(session, agent_id):
    """Look up agent by its public agent_id string."""
    return session.query(Agent).filter_by(agent_id=agent_id).first()


def _log_file_event(session, agent_db_id, user_id, action, details, ip):
    log = Log(
        agent_id=agent_db_id,
        user_id=user_id,
        action_type='file',
        action=action,
        details=details if isinstance(details, str) else json.dumps(details),
        result='success',
        ip_address=ip,
    )
    session.add(log)


def _queue_command(session, agent_db_id, cmd_type, cmd_data_dict):
    """Create a pending Command row and return (command, id)."""
    command = Command(
        agent_id=agent_db_id,
        command=json.dumps({'type': cmd_type, **cmd_data_dict}),
        status='pending',
    )
    session.add(command)
    session.flush()          # populates command.id
    return command


# ─── Browse (file listing) ───

@files_bp.route('/<agent_id>/browse', methods=['POST'])
@teacher_required
def browse_files(agent_id):
    """Send a browse / directory-listing command to the agent."""
    data = request.get_json() or {}
    path = data.get('path', '/')

    session = get_session()
    try:
        agent = _find_agent(session, agent_id)
        if not agent:
            return jsonify({'error': 'Agent not found'}), 404

        command = _queue_command(session, agent.id, 'browse', {'path': path})
        _log_file_event(session, agent.id,
                        g.current_user.get('user_id') if g.current_user else None,
                        'FILE_BROWSE', f'Browse requested: {path}',
                        request.remote_addr)
        session.commit()

        return jsonify({
            'success': True,
            'command_id': command.id,
            'message': 'Browse command sent',
        })
    finally:
        close_session(session)


# ─── List (legacy alias kept for backwards compat) ───

@files_bp.route('/<agent_id>/list', methods=['POST'])
@teacher_required
def list_files(agent_id):
    """Queue a file listing request (legacy endpoint)."""
    data = request.get_json() or {}
    path = data.get('path', '/')

    session = get_session()
    try:
        agent = _find_agent(session, agent_id)
        if not agent:
            return jsonify({'error': 'Agent not found'}), 404

        command = _queue_command(session, agent.id, 'file_list', {'path': path})
        session.commit()

        return jsonify({
            'success': True,
            'command_id': command.id,
            'message': 'File listing queued',
        })
    finally:
        close_session(session)


# ─── Download file FROM agent ───

@files_bp.route('/<agent_id>/download', methods=['POST'])
@teacher_required
def download_file(agent_id):
    """Queue a file download from the agent to the server."""
    data = request.get_json()
    if not data or 'path' not in data:
        return jsonify({'error': 'File path required'}), 400

    filepath = data['path']

    session = get_session()
    try:
        agent = _find_agent(session, agent_id)
        if not agent:
            return jsonify({'error': 'Agent not found'}), 404

        # Create transfer record
        transfer = FileTransfer(
            agent_id=agent.id,
            filepath=filepath,
            filename=os.path.basename(filepath),
            direction='download',
            status='pending',
        )
        session.add(transfer)
        session.flush()

        # Queue the download command — the agent will upload the file back
        command = _queue_command(session, agent.id, 'download', {
            'path': filepath,
            'transfer_id': transfer.id
        })

        _log_file_event(session, agent.id,
                        g.current_user.get('user_id') if g.current_user else None,
                        'FILE_DOWNLOAD', f'Download requested: {filepath}',
                        request.remote_addr)
        session.commit()

        return jsonify({
            'success': True,
            'transfer_id': transfer.id,
            'command_id': command.id,
            'message': 'Download queued',
        })
    finally:
        close_session(session)


# ─── Upload file TO agent ───

@files_bp.route('/<agent_id>/upload', methods=['POST'])
@teacher_required
def upload_to_agent(agent_id):
    """Upload a file from operator to be sent to the agent."""
    if 'file' not in request.files:
        return jsonify({'error': 'No file provided'}), 400

    file = request.files['file']
    dest_path = request.form.get('dest_path', '/tmp/')

    if file.filename == '':
        return jsonify({'error': 'No file selected'}), 400

    session = get_session()
    try:
        agent = _find_agent(session, agent_id)
        if not agent:
            return jsonify({'error': 'Agent not found'}), 404

        # Save file on the server
        upload_dir = os.path.join(config.UPLOAD_FOLDER, 'to_agent', agent_id)
        os.makedirs(upload_dir, exist_ok=True)
        save_path = os.path.join(upload_dir, file.filename)
        file.save(save_path)

        file_size = os.path.getsize(save_path)

        # Transfer record
        transfer = FileTransfer(
            agent_id=agent.id,
            filename=file.filename,
            filepath=dest_path,
            size_bytes=file_size,
            direction='upload',
            status='pending',
        )
        session.add(transfer)
        session.flush()

        # Queue command — agent will download the file from the server
        command = _queue_command(session, agent.id, 'upload', {
            'file_id': transfer.id,
            'filename': file.filename,
            'dest_path': os.path.join(dest_path, file.filename),
            'url': f'/api/files/agent-download/{transfer.id}',
        })

        _log_file_event(session, agent.id,
                        g.current_user.get('user_id') if g.current_user else None,
                        'FILE_UPLOAD',
                        f'Upload queued: {file.filename} → {dest_path}',
                        request.remote_addr)
        session.commit()

        return jsonify({
            'success': True,
            'transfer_id': transfer.id,
            'command_id': command.id,
            'message': 'Upload queued',
        })
    finally:
        close_session(session)


# ─── Agent pulls a queued file from the server ───

@files_bp.route('/agent-download/<int:transfer_id>', methods=['GET'])
def agent_download_file(transfer_id):
    """Agent downloads a file that was uploaded by the operator."""
    session = get_session()
    try:
        transfer = session.query(FileTransfer).filter_by(id=transfer_id).first()
        if not transfer:
            return jsonify({'error': 'File not found'}), 404

        # Find the stored file
        # We need the agent's agent_id string to locate the directory
        agent = session.query(Agent).filter_by(id=transfer.agent_id).first()
        if not agent:
            return jsonify({'error': 'Agent not found'}), 404

        stored_path = os.path.join(
            config.UPLOAD_FOLDER, 'to_agent', agent.agent_id, transfer.filename
        )
        if not os.path.exists(stored_path):
            return jsonify({'error': 'File not found on disk'}), 404

        transfer.status = 'completed'
        transfer.completed_at = datetime.utcnow()
        session.commit()

        return send_file(stored_path, as_attachment=True, download_name=transfer.filename)
    finally:
        close_session(session)


# ─── Agent pushes a file (download-from-agent result) ───

@files_bp.route('/receive', methods=['POST'])
def receive_file():
    """Receive a file uploaded by the agent (binary body, metadata in headers)."""
    agent_id_str = request.headers.get('X-Agent-ID')
    file_path_b64 = request.headers.get('X-File-Path', '')
    command_id = request.headers.get('X-Command-ID', '')
    transfer_id = request.headers.get('X-Transfer-ID')
    
    file_data = None
    is_base64 = False
    
    # Check for JSON payload (used by Python agents)
    if request.is_json:
        data = request.get_json()
        # Some agents might send agent_id in JSON, but typically it is authenticated via other means or headers.
        # However, the Linux agent template uses specific keys:
        if 'content' in data:
            file_data = data['content']
            is_base64 = True
            
            if 'filename' in data:
                # Store as path for logic below
                file_path_b64 = base64.b64encode(data['filename'].encode()).decode()
            
            if 'transfer_id' in data:
                transfer_id = data['transfer_id']
                
            # If agent_id not in headers, try to find it (unlikely for current agent template)
            # The agent template DOES NOT send X-Agent-ID header in safe_request by default??
            # We might need to rely on the transfer_id to find the agent if headers are missing.

    if not agent_id_str and transfer_id:
        # Try to look up agent from transfer
        session = get_session()
        try:
            t = session.query(FileTransfer).filter_by(id=transfer_id).first()
            if t:
                agent = session.query(Agent).get(t.agent_id)
                if agent:
                    agent_id_str = agent.agent_id
        except:
            pass
        finally:
            close_session(session)

    if not agent_id_str:
        return jsonify({'error': 'Agent ID required'}), 400

    try:
        if file_path_b64:
            original_path = base64.b64decode(file_path_b64).decode('utf-8') 
        else:
            original_path = 'unknown'
    except Exception:
        original_path = file_path_b64

    if not original_path or original_path == 'unknown':
         if request.is_json and 'filename' in request.get_json():
              original_path = request.get_json()['filename']

    filename = os.path.basename(original_path) if original_path != 'unknown' else f'upload_{uuid.uuid4().hex[:8]}'

    session = get_session()
    try:
        agent = _find_agent(session, agent_id_str)
        if not agent:
            return jsonify({'error': 'Agent not found'}), 404

        # Save to disk
        agent_dir = os.path.join(config.UPLOAD_FOLDER, agent_id_str)
        os.makedirs(agent_dir, exist_ok=True)

        save_path = os.path.join(agent_dir, filename)
        # Handle duplicates
        if os.path.exists(save_path):
            name, ext = os.path.splitext(filename)
            filename = f'{name}_{uuid.uuid4().hex[:6]}{ext}'
            save_path = os.path.join(agent_dir, filename)

        if file_data is None:
            file_data = request.get_data()
        elif is_base64:
            try:
                file_data = base64.b64decode(file_data)
            except:
                pass # Already bytes?

        with open(save_path, 'wb') as f:
            f.write(file_data)

        # Update existing transfer or create new record
        transfer = None
        if transfer_id:
            transfer = session.query(FileTransfer).filter_by(id=transfer_id).first()
        
        if transfer:
            transfer.status = 'completed'
            transfer.completed_at = datetime.utcnow()
            transfer.size_bytes = len(file_data)
            # Ensure filename matches where we actually saved it
            # transfer.filepath might be the remote path, filename is the local name
            # We keep filepath as is (source)
            pass 
        else:
            transfer = FileTransfer(
                agent_id=agent.id,
                filename=filename,
                filepath=original_path,
                size_bytes=len(file_data),
                direction='download', # Agent uploaded it, so from server perspective it's an agent-upload (download from agent)
                status='completed',
                completed_at=datetime.utcnow(),
            )
            session.add(transfer)

        # Update the originating command if present
        if command_id:
            cmd = session.query(Command).filter_by(id=int(command_id)).first() if command_id.isdigit() else None
            if cmd:
                cmd.status = 'completed'
                cmd.completed_at = datetime.utcnow()
                cmd.result = json.dumps({
                    'filename': filename,
                    'size': len(file_data),
                    'stored_path': save_path,
                })

        _log_file_event(session, agent.id, None,
                        'FILE_RECEIVED',
                        f'File {filename} ({len(file_data)} bytes) from {original_path}',
                        request.remote_addr)
        session.commit()

        return jsonify({
            'success': True,
            'filename': filename,
            'size': len(file_data),
        })
    finally:
        close_session(session)


# ─── Agent pushes a screenshot ───

@files_bp.route('/screenshot', methods=['POST'])
def receive_screenshot():
    """Receive a screenshot uploaded by the agent."""
    agent_id_str = request.headers.get('X-Agent-ID')
    command_id = request.headers.get('X-Command-ID', '')

    if not agent_id_str:
        return jsonify({'error': 'Agent ID required'}), 400

    session = get_session()
    try:
        agent = _find_agent(session, agent_id_str)
        if not agent:
            return jsonify({'error': 'Agent not found'}), 404

        # Save screenshot
        ss_dir = os.path.join(config.UPLOAD_FOLDER, 'screenshots', agent_id_str)
        os.makedirs(ss_dir, exist_ok=True)

        filename = f'screenshot_{datetime.utcnow().strftime("%Y%m%d_%H%M%S")}.png'
        save_path = os.path.join(ss_dir, filename)

        file_data = request.get_data()
        with open(save_path, 'wb') as f:
            f.write(file_data)

        # Update originating command
        if command_id:
            cmd = session.query(Command).filter_by(id=int(command_id)).first() if command_id.isdigit() else None
            if cmd:
                cmd.status = 'completed'
                cmd.completed_at = datetime.utcnow()
                cmd.result = json.dumps({
                    'screenshot_path': save_path,
                    'size': len(file_data),
                })

        _log_file_event(session, agent.id, None,
                        'SCREENSHOT_RECEIVED',
                        f'Screenshot {filename} ({len(file_data)} bytes)',
                        request.remote_addr)
        session.commit()

        return jsonify({'success': True, 'filename': filename})
    finally:
        close_session(session)


# ─── Operator downloads a received file ───

@files_bp.route('/download/<int:transfer_id>', methods=['GET'])
@token_required
def get_downloaded_file(transfer_id):
    """Download a file that was received from an agent."""
    session = get_session()
    try:
        transfer = session.query(FileTransfer).filter_by(id=transfer_id).first()
        if not transfer:
            return jsonify({'error': 'Transfer not found'}), 404
        if transfer.status != 'completed':
            return jsonify({'error': 'Transfer not completed'}), 400

        # Look up agent to find storage dir
        agent = session.query(Agent).filter_by(id=transfer.agent_id).first()
        agent_id_str = agent.agent_id if agent else 'unknown'

        file_path = os.path.join(config.UPLOAD_FOLDER, agent_id_str, transfer.filename)
        if not os.path.exists(file_path):
            return jsonify({'error': 'File not found on disk'}), 404

        return send_file(file_path, as_attachment=True, download_name=transfer.filename)
    finally:
        close_session(session)


# ─── List transfers ───

@files_bp.route('/transfers', methods=['GET'])
@token_required
def list_transfers():
    """List all file transfers, optionally filtered by agent_id."""
    session = get_session()
    try:
        agent_id_str = request.args.get('agent_id')

        query = session.query(FileTransfer)
        if agent_id_str:
            agent = _find_agent(session, agent_id_str)
            if agent:
                query = query.filter_by(agent_id=agent.id)

        transfers = query.order_by(FileTransfer.created_at.desc()).limit(100).all()
        return jsonify({
            'success': True,
            'transfers': [t.to_dict() for t in transfers],
        })
    finally:
        close_session(session)


# ─── Quick-action helpers (delete, rename, mkdir) ───

@files_bp.route('/<agent_id>/delete', methods=['POST'])
@teacher_required
def delete_file(agent_id):
    """Queue a file/directory deletion on the agent."""
    data = request.get_json() or {}
    path = data.get('path')
    if not path:
        return jsonify({'error': 'Path required'}), 400
    return _queue_file_action(agent_id, 'file_delete', {'path': path})


@files_bp.route('/<agent_id>/rename', methods=['POST'])
@teacher_required
def rename_file(agent_id):
    """Queue a rename on the agent."""
    data = request.get_json() or {}
    old_path = data.get('old_path')
    new_path = data.get('new_path')
    if not old_path or not new_path:
        return jsonify({'error': 'Both old_path and new_path required'}), 400
    return _queue_file_action(agent_id, 'file_rename', {'old_path': old_path, 'new_path': new_path})


@files_bp.route('/<agent_id>/mkdir', methods=['POST'])
@teacher_required
def make_directory(agent_id):
    """Queue a directory creation on the agent."""
    data = request.get_json() or {}
    path = data.get('path')
    if not path:
        return jsonify({'error': 'Path required'}), 400
    return _queue_file_action(agent_id, 'file_mkdir', {'path': path})


def _queue_file_action(agent_id, cmd_type, params):
    """Generic helper — queue any file-related command."""
    session = get_session()
    try:
        agent = _find_agent(session, agent_id)
        if not agent:
            return jsonify({'error': 'Agent not found'}), 404

        command = _queue_command(session, agent.id, cmd_type, params)
        _log_file_event(session, agent.id,
                        g.current_user.get('user_id') if g.current_user else None,
                        cmd_type.upper(),
                        json.dumps(params),
                        request.remote_addr)
        session.commit()

        return jsonify({
            'success': True,
            'command_id': command.id,
            'message': f'{cmd_type} queued',
        })
    finally:
        close_session(session)
