# C2 Framework

**⚠️ WARNING: This software is for educational purposes only. Using this on systems without explicit authorization is illegal. The author holds no responsibility for any misuse.**

A modern, web-based Command and Control (C2) Framework designed for educational penetration testing and red teaming. It features a scalable multi-platform agent system, real-time command execution, dynamic payload generation, and a sleek, unified web dashboard.

## ✨ Features

- **Centralized Dashboard**: A unified, responsive frontend interface built with modern web technologies (HTML, CSS, JS).
- **Multi-Platform Agents**: Support for generating payloads for both Linux (ELF) and Windows (EXE/Python).
- **Dynamic Payload Generator**: Automatically compile customized agents on the fly using PyInstaller directly from the dashboard.
- **Real-Time Communication**: WebSocket and HTTP-based heartbeats for instantaneous status updates and command streaming.
- **Remote Command Execution**: Execute arbitrary terminal commands on remote systems.
- **File Management**: Securely download and upload files between the C2 server and the target agents.
- **System Monitoring & Geo-Location**: Keep track of agent location, system specs, online/offline status, and agent health.
- **Screen Capture**: Capture remote screenshots directly from Windows and Linux endpoints.
- **Secure Authentication**: JWT-based secure authentication mechanism for the administration panel.

## 🗂️ Project Structure

- `server/` - The backend server implemented in Python (Flask, WebSockets, SQLAlchemy). Contains the core REST API handling agent connections, database models, and PyInstaller logic.
- `frontend/` - Static files for the web-based administrator dashboard (HTML, CSS, Vanilla JS).
- `generator/` - Templates and logic for generating cross-platform payload binaries.
- `agents/` - Directory where generated executable agents are stored.

## 🚀 Installation & Setup

### Prerequisites

- Python 3.8+
- PyInstaller (for compiling payloads)
- Required system packages for Python compilation (e.g., `build-essential` on Linux)

### 1. Clone the repository

```bash
git clone https://github.com/yourusername/c2-framework.git
cd c2-framework
```

### 2. Set up the Python Backend

We recommend using a virtual environment:

```bash
cd server
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 3. Run the Server

```bash
# Inside the server directory
python app.py
```

The C2 framework will start, initializing the SQLite database on its first run. 
By default, the server and frontend dashboard run on `http://0.0.0.0:5000`.

## 💻 Usage

1. Open your web browser and navigate to `http://localhost:5000`.
2. Login using the default administrator credentials:
   - **Username**: `admin`
   - **Password**: `admin123`
3. Generate a new payload via the **Generator** tab in the dashboard.
4. Execute the payload on the target machine.
5. Watch the agent appear in your dashboard dynamically, and interact with the connected system.

## 🛡️ Security Note

This framework uses default credentials out of the box (`admin:admin123`). Ensure you change these in `server/app.py` or modify the database explicitly if you plan to launch this on any accessible interface to prevent unauthorized access to the Command and Control server.

## 🤝 Contributing

Contributions, issues, and feature requests are welcome! Feel free to check the [issues page](../../issues). 

## 📝 License

This project is open-source and available under the MIT License.
