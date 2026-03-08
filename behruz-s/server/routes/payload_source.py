"""
Helper function to generate source-only payloads
Used when cross-compilation is not available
"""
from flask import send_file
from io import BytesIO
import secrets

def generate_source_payload(data, platform_type, get_agent_template_content, config):
    """Generate Python source code payload instead of compiled binary"""

    server = data.get('server')
    port = data.get('port', config.PORT)
    protocol = data.get('protocol', 'http')
    anti_debug = data.get('anti_debug', False)
    encryption_enabled = data.get('encryption', True)
    auto_reconnect = data.get('auto_reconnect', 0)

    try:
        port = int(port)
    except (TypeError, ValueError):
        port = config.PORT

    if protocol not in ('http', 'https'):
        protocol = 'http'

    # Use server's AES key (agents must use same key as server)
    encryption_key = config.AES_KEY

    # Read template
    agent_code = get_agent_template_content()
    if not agent_code.strip():
        raise FileNotFoundError("agent_template.py not found or empty")

    # Inject Config
    agent_code = agent_code.replace('{{SERVER_URL}}', f"{protocol}://{server}:{port}")
    agent_code = agent_code.replace('{{POLL_INTERVAL}}', '5')
    agent_code = agent_code.replace('{{AES_KEY}}', encryption_key)
    agent_code = agent_code.replace('{{ANTI_DEBUG}}', str(anti_debug))
    agent_code = agent_code.replace('{{AUTO_RECONNECT}}', str(auto_reconnect > 0))
    agent_code = agent_code.replace('{{RECONNECT_INTERVAL}}', str(auto_reconnect if auto_reconnect > 0 else 10))
    agent_code = agent_code.replace('{{ENCRYPTION_ENABLED}}', str(encryption_enabled))

    # Add requirements comment at top
    requirements_comment = """# Requirements (install with: pip install -r requirements.txt):
# pip install requests pycryptodome pillow pyautogui

"""
    agent_code = requirements_comment + agent_code

    # Determine filename
    if platform_type == 'windows':
        filename = 'agent_windows.py'
    elif platform_type == 'linux':
        filename = 'agent_linux.py'
    else:
        filename = f'agent_{platform_type}.py'

    return send_file(
        BytesIO(agent_code.encode('utf-8')),
        as_attachment=True,
        download_name=filename,
        mimetype='text/x-python'
    )
