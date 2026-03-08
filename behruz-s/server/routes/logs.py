from flask import Blueprint, request, jsonify, make_response
from models import get_session, close_session, Log, User, Agent
from utils import token_required
import csv
import json
import io
from datetime import datetime
from sqlalchemy import desc

logs_bp = Blueprint('logs', __name__, url_prefix='/api/logs')

@logs_bp.route('', methods=['GET'])
@token_required
def get_logs():
    """Get logs with filtering"""
    session = get_session()
    try:
        query = session.query(Log)
        
        # Filtering
        action_type = request.args.get('action_type') or request.args.get('type')
        if action_type:
            query = query.filter(Log.action_type == action_type)

        result = request.args.get('result')
        if result:
            query = query.filter(Log.result == result)
            
        agent_id = request.args.get('agent_id')
        if agent_id:
            # Resolving logic if passed string ID vs int ID is handled by caller or join
            # Assuming client passes int ID or we join Agent
            pass 
            
        # Date range
        start_date = request.args.get('start_date')
        if start_date:
            query = query.filter(Log.timestamp >= datetime.fromisoformat(start_date))
            
        limit = request.args.get('limit', type=int) or 100
        offset = request.args.get('offset', type=int) or 0

        logs = query.order_by(desc(Log.timestamp)).offset(offset).limit(limit).all()
        
        # Enrich with names
        results = []
        for log in logs:
            log_dict = log.to_dict()
            if log.agent:
                log_dict['agent_name'] = log.agent.hostname
            if log.user:
                log_dict['username'] = log.user.username
            results.append(log_dict)
            
        return jsonify({
            'success': True,
            'logs': results
        })
    finally:
        close_session(session)

@logs_bp.route('/export', methods=['GET'])
@token_required
def export_logs():
    """Export logs to CSV, JSON, PDF, TXT"""
    format_type = request.args.get('format', 'csv')
    session = get_session()
    try:
        logs = session.query(Log).order_by(desc(Log.timestamp)).all()
        
        # Prepare data
        data = []
        for log in logs:
            item = log.to_dict()
            item['agent_name'] = log.agent.hostname if log.agent else 'N/A'
            item['username'] = log.user.username if log.user else 'System'
            data.append(item)
            
        if format_type == 'json':
            response = make_response(json.dumps(data, indent=2))
            response.headers['Content-Type'] = 'application/json'
            response.headers['Content-Disposition'] = 'attachment; filename=logs.json'
            return response
            
        elif format_type == 'csv':
            si = io.StringIO()
            cw = csv.writer(si)
            cw.writerow(['ID', 'Timestamp', 'Agent', 'User', 'Type', 'Action', 'Result', 'IP', 'Duration'])
            for item in data:
                cw.writerow([
                    item['id'], item['timestamp'], item['agent_name'], item['username'],
                    item['action_type'], item['action'], item['result'], 
                    item['ip_address'], item.get('duration_ms', '')
                ])
            response = make_response(si.getvalue())
            response.headers['Content-Type'] = 'text/csv'
            response.headers['Content-Disposition'] = 'attachment; filename=logs.csv'
            return response
            
        elif format_type == 'txt':
            content = "C2 FRAMEWORK LOGS\n"
            content += "="*50 + "\n\n"
            for item in data:
                content += f"[{item['timestamp']}] {item['action_type'].upper()}: {item['action']}\n"
                content += f"User: {item['username']} | Agent: {item['agent_name']} | IP: {item['ip_address']}\n"
                content += f"Result: {item['result']} | Duration: {item.get('duration_ms', 0)}ms\n"
                content += "-"*30 + "\n"
                
            response = make_response(content)
            response.headers['Content-Type'] = 'text/plain'
            response.headers['Content-Disposition'] = 'attachment; filename=logs.txt'
            return response

        elif format_type == 'pdf':
            from reportlab.lib import colors
            from reportlab.lib.pagesizes import letter
            from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph
            from reportlab.lib.styles import getSampleStyleSheet
            
            buffer = io.BytesIO()
            doc = SimpleDocTemplate(buffer, pagesize=letter)
            elements = []
            
            styles = getSampleStyleSheet()
            elements.append(Paragraph("C2 Framework Usage Report", styles['Title']))
            
            table_data = [['Time', 'Type', 'User', 'Action', 'Result']]
            for item in data: # Limit for PDF readability?
                table_data.append([
                    item['timestamp'][:19], # Truncate time
                    item['action_type'],
                    item['username'],
                    item['action'][:30] + '...' if len(item['action']) > 30 else item['action'],
                    item['result']
                ])
                
            t = Table(table_data)
            t.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('GRID', (0, 0), (-1, -1), 1, colors.black)
            ]))
            elements.append(t)
            
            doc.build(elements)
            buffer.seek(0)
            
            response = make_response(buffer.getvalue())
            response.headers['Content-Type'] = 'application/pdf'
            response.headers['Content-Disposition'] = 'attachment; filename=logs.pdf'
            return response
            
        return jsonify({'error': 'Invalid format'}), 400
        
    finally:
        close_session(session)
