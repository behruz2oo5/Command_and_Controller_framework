"""
C2 Framework - API Test Script
Verifies all API endpoints are working correctly
"""
import urllib.request
import urllib.error
import json
import sys

BASE_URL = "http://localhost:5000"
TOKEN = None

def test(name, passed, details=""):
    status = "[PASS]" if passed else "[FAIL]"
    print(f"{status}: {name}")
    if details and not passed:
        print(f"       Details: {details}")
    return passed

def api_request(endpoint, method="GET", data=None, auth=True):
    """Make API request"""
    global TOKEN
    url = f"{BASE_URL}/api{endpoint}"
    
    headers = {'Content-Type': 'application/json'}
    if auth and TOKEN:
        headers['Authorization'] = f'Bearer {TOKEN}'
    
    body = json.dumps(data).encode() if data else None
    
    try:
        req = urllib.request.Request(url, data=body, headers=headers, method=method)
        with urllib.request.urlopen(req, timeout=10) as response:
            return json.loads(response.read().decode()), response.status
    except urllib.error.HTTPError as e:
        return {'error': e.reason}, e.code
    except Exception as e:
        return {'error': str(e)}, 0

def run_tests():
    global TOKEN
    passed = 0
    failed = 0
    
    print("\n" + "="*60)
    print("C2 FRAMEWORK - API VERIFICATION TESTS")
    print("="*60 + "\n")
    
    # 1. Health Check
    print("[1. Server Health]")
    resp, status = api_request("/health", auth=False)
    if test("Health endpoint", status == 200 and resp.get('status') == 'healthy'):
        passed += 1
    else:
        failed += 1
    
    # 2. Authentication
    print("\n[2. Authentication]")
    
    # Login with valid credentials
    resp, status = api_request("/auth/login", "POST", 
        {"username": "admin", "password": "admin123"}, auth=False)
    if test("Login with valid credentials", status == 200 and resp.get('success')):
        TOKEN = resp.get('token')
        passed += 1
    else:
        failed += 1
        print(f"       Response: {resp}")
    
    # Login with invalid credentials
    resp, status = api_request("/auth/login", "POST",
        {"username": "admin", "password": "wrongpass"}, auth=False)
    if test("Reject invalid credentials", status == 401):
        passed += 1
    else:
        failed += 1
    
    # Get current user
    resp, status = api_request("/auth/me")
    if test("Get current user", status == 200 and resp.get('user', {}).get('username') == 'admin'):
        passed += 1
    else:
        failed += 1
    
    # 3. Server Stats
    print("\n[3. Server Stats]")
    resp, status = api_request("/stats")
    if test("Get server stats", status == 200 and 'stats' in resp):
        passed += 1
    else:
        failed += 1
    
    # 4. Agents API
    print("\n[4. Agents API]")
    resp, status = api_request("/agents")
    if test("List agents", status == 200 and 'agents' in resp):
        passed += 1
    else:
        failed += 1
    
    # 5. Logs API
    print("\n[5. Logs API]")
    resp, status = api_request("/logs")
    if test("Get logs", status == 200 and 'logs' in resp):
        passed += 1
    else:
        failed += 1
    
    resp, status = api_request("/logs/stats")
    if test("Get log stats", status == 200 and 'stats' in resp):
        passed += 1
    else:
        failed += 1
    
    # 6. Payload Generator
    print("\n[6. Payload Generator]")
    
    # Windows payload (don't actually download, just verify endpoint)
    req = urllib.request.Request(
        f"{BASE_URL}/api/payload/windows",
        data=json.dumps({"server": "192.168.1.100", "port": 5000}).encode(),
        headers={
            'Content-Type': 'application/json',
            'Authorization': f'Bearer {TOKEN}'
        },
        method="POST"
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as response:
            content = response.read()
            # Check if response contains Python agent code
            if test("Windows payload generation", 
                    response.status == 200 and b'C2 Agent' in content):
                passed += 1
            else:
                failed += 1
    except Exception as e:
        test("Windows payload generation", False, str(e))
        failed += 1
    
    # Linux payload
    req = urllib.request.Request(
        f"{BASE_URL}/api/payload/linux",
        data=json.dumps({"server": "192.168.1.100", "port": 5000}).encode(),
        headers={
            'Content-Type': 'application/json',
            'Authorization': f'Bearer {TOKEN}'
        },
        method="POST"
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as response:
            if test("Linux payload generation", response.status == 200):
                passed += 1
            else:
                failed += 1
    except Exception as e:
        test("Linux payload generation", False, str(e))
        failed += 1
    
    # Android config
    resp, status = api_request("/payload/android", "POST",
        {"server": "192.168.1.100", "port": 5000, "app_name": "Test"})
    if test("Android config generation", status == 200 and 'config' in resp):
        passed += 1
    else:
        failed += 1
    
    # 7. File Operations
    print("\n[7. File Operations]")
    resp, status = api_request("/files/transfers")
    if test("List file transfers", status == 200):
        passed += 1
    else:
        failed += 1
    
    # Summary
    print("\n" + "="*60)
    print(f"RESULTS: {passed} passed, {failed} failed")
    print("="*60)
    
    return failed == 0

if __name__ == '__main__':
    success = run_tests()
    sys.exit(0 if success else 1)
