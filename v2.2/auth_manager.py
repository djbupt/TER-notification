"""
Auth Manager Module
Automatic session authentication and refresh using CDP (Chrome DevTools Protocol)
Supports iframe capture and large postData extraction
"""

import json
import subprocess
import time
import os
import socket
import requests
from datetime import datetime
import websocket
from urllib.parse import parse_qs

class AuthManager:
    def __init__(self, config_path="config.json"):
        with open(config_path, 'r') as f:
            self.config = json.load(f)
        
        self.report_url = self.config['salesforce']['report_url']
        self.report_id = self.config['salesforce']['report_id']
        self.auth_cache_file = "auth_cache.json"
        
        # Edge configuration
        self.edge_path = self._find_edge_path()
        self.edge_profile_dir = os.path.join(os.getcwd(), "edge_profile")
        self.debug_port = 9222
        
        # Ensure profile directory exists
        os.makedirs(self.edge_profile_dir, exist_ok=True)
        
        # Initialize credential capture state
        self._valid_credentials_captured = False
        self._captured_credentials = None
        self._target_host = None  # Store the target host from aura request
    
    def _find_edge_path(self):
        """Find Microsoft Edge executable path"""
        possible_paths = [
            r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
            r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
            os.path.expandvars(r"%LOCALAPPDATA%\Microsoft\Edge\Application\msedge.exe")
        ]
        
        for path in possible_paths:
            if os.path.exists(path):
                return path
        
        return "msedge.exe"
    
    def _check_debug_port(self):
        """Check if Edge is running with debug port"""
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(1)
            result = sock.connect_ex(('127.0.0.1', self.debug_port))
            sock.close()
            return result == 0
        except:
            return False
    
    def _get_debugger_url(self):
        """Get CDP debugger URL from Edge"""
        try:
            response = requests.get(f"http://127.0.0.1:{self.debug_port}/json/version")
            if response.status_code == 200:
                return f"ws://127.0.0.1:{self.debug_port}"
        except:
            pass
        return None
    
    def _get_tabs(self):
        """Get list of tabs from CDP"""
        try:
            response = requests.get(f"http://127.0.0.1:{self.debug_port}/json")
            if response.status_code == 200:
                return response.json()
        except:
            pass
        return []
    
    def ensure_debug_edge(self):
        """Ensure Edge is running with debug port and navigate to report page"""
        if self._check_debug_port():
            print("[AuthManager] Edge debug port already running")
            # Navigate to report page
            self._navigate_to_report()
            return True
        
        print("[AuthManager] Starting Edge with debug port...")
        
        cmd = [
            self.edge_path,
            f"--remote-debugging-port={self.debug_port}",
            f"--user-data-dir={self.edge_profile_dir}",
            self.report_url  # Open report page directly
        ]
        
        try:
            subprocess.Popen(cmd)
            print("[AuthManager] Edge started. Waiting for initialization...")
            time.sleep(5)
            
            if self._check_debug_port():
                print("[AuthManager] Edge debug port ready")
                return True
            else:
                print("[AuthManager] Failed to connect to debug port")
                return False
        except Exception as e:
            print(f"[AuthManager] Error starting Edge: {e}")
            return False
    
    def _navigate_to_report(self):
        """Navigate to report page using CDP"""
        tabs = self._get_tabs()
        if not tabs:
            print("[AuthManager] No tabs found")
            return False
        
        # Use first tab
        tab = tabs[0]
        ws_url = tab.get('webSocketDebuggerUrl')
        
        if not ws_url:
            print("[AuthManager] No WebSocket URL found")
            return False
        
        try:
            ws = websocket.create_connection(ws_url, timeout=10)
            
            # Navigate to report
            ws.send(json.dumps({
                "id": 1,
                "method": "Page.navigate",
                "params": {"url": self.report_url}
            }))
            
            ws.close()
            print(f"[AuthManager] Navigated to report page")
            time.sleep(3)  # Wait for navigation
            return True
        except Exception as e:
            print(f"[AuthManager] Error navigating: {e}")
            return False
    
    def refresh_auth(self, timeout=60):
        """
        Refresh authentication using CDP with iframe support
        Returns: True if successful, False otherwise
        """
        print("[AuthManager] Starting authentication refresh...")
        
        if not self.ensure_debug_edge():
            return False
        
        # Wait for page to load and check if SSO login is needed
        print("[AuthManager] Waiting for page to load...")
        time.sleep(5)
        
        tabs = self._get_tabs()
        if not tabs:
            print("[AuthManager] No tabs found")
            return False
        
        salesforce_tab = None
        for tab in tabs:
            if self.report_url in tab.get('url', '') or 'dellservices.lightning.force.com' in tab.get('url', ''):
                salesforce_tab = tab
                break
        
        if not salesforce_tab:
            print("[AuthManager] Salesforce tab not found, using first available tab")
            if tabs:
                salesforce_tab = tabs[0]
            else:
                print("[AuthManager] No tabs available")
                return False
        
        ws_url = salesforce_tab.get('webSocketDebuggerUrl')
        if not ws_url:
            print("[AuthManager] No WebSocket URL found")
            return False
        
        print("[AuthManager] Connecting to CDP WebSocket...")
        
        try:
            ws = websocket.create_connection(ws_url, timeout=10)
            self._ws = ws
            
            # Enable auto-attach for iframes
            print("[AuthManager] Enabling auto-attach for iframes...")
            ws.send(json.dumps({
                "id": 1,
                "method": "Target.setAutoAttach",
                "params": {
                    "autoAttach": True,
                    "waitForDebuggerOnStart": False,
                    "flatten": True
                }
            }))
            
            # Enable Network
            print("[AuthManager] Enabling Network domain...")
            ws.send(json.dumps({
                "id": 2,
                "method": "Network.enable",
                "params": {
                    "maxTotalBufferSize": 100000000,
                    "maxResourceBufferSize": 100000000
                }
            }))
            
            # Enable Runtime
            print("[AuthManager] Enabling Runtime domain...")
            ws.send(json.dumps({
                "id": 3,
                "method": "Runtime.enable"
            }))
            
            # Wait for confirmations
            time.sleep(2)
            
            # Reload page
            print("[AuthManager] Reloading page to capture authentication...")
            ws.send(json.dumps({
                "id": 4,
                "method": "Page.reload",
                "params": {"ignoreCache": True}
            }))
            
            # Capture credentials with extended timeout
            credentials = self._capture_credentials(ws, timeout)
            
            ws.close()
            
            if credentials:
                self._save_credentials(credentials)
                return True
            else:
                print("[AuthManager] Failed to capture credentials")
                return False
                
        except Exception as e:
            print(f"[AuthManager] CDP connection error: {e}")
            return False
    
    def _capture_credentials(self, ws, timeout=60):
        """Capture credentials from network requests with iframe support"""
        start_time = time.time()
        credentials = None
        request_id_to_session = {}
        tried_runtime_fallback = False
        
        # Store ws reference for sending commands
        self._ws = ws
        
        while time.time() - start_time < timeout:
            try:
                message = ws.recv()
                if not message:
                    continue
                
                data = json.loads(message)
                
                # Handle nested messages from iframes
                if data.get('method') == 'Target.receivedMessageFromTarget':
                    session_id = data.get('params', {}).get('sessionId')
                    message_data = json.loads(data.get('params', {}).get('message', '{}'))
                    self._process_network_message(message_data, session_id, request_id_to_session)
                else:
                    self._process_network_message(data, None, request_id_to_session)
                
                # Check if we have valid credentials
                if self._valid_credentials_captured:
                    credentials = self._captured_credentials
                    break
                
                # If we have token/context but no cookies, wait for cookie response
                if self._captured_credentials and 'cookie' not in self._captured_credentials:
                    if self._wait_for_cookie_response(timeout=5):
                        credentials = self._captured_credentials
                        break
                
                # If no credentials after 30 seconds, try Runtime.evaluate fallback
                if not tried_runtime_fallback and (time.time() - start_time) > 30:
                    print("[AuthManager] No credentials from network, trying Runtime.evaluate fallback...")
                    self._try_runtime_extract()
                    tried_runtime_fallback = True
                    
            except websocket.WebSocketTimeoutException:
                continue
            except Exception as e:
                print(f"[AuthManager] Error capturing: {e}")
                time.sleep(0.5)
                continue
        
        return credentials
    
    def _process_network_message(self, data, session_id, request_id_to_session):
        """Process network message from CDP"""
        method = data.get('method')
        
        if method == 'Network.requestWillBeSent':
            request = data.get('params', {}).get('request', {})
            request_id = data.get('params', {}).get('requestId')
            url = request.get('url', '')
            
            # Store session_id for this request
            if session_id:
                request_id_to_session[request_id] = session_id
            
            # Log all aura/force.com requests for debugging
            if '/aura' in url or 'force.com' in url:
                has_post_data = 'postData' in request
                print(f"[DEBUG] {request.get('method')} {url[:80]}... hasPostData={has_post_data}")
            
            # Look for /aura POST request
            if '/aura' in url and request.get('method') == 'POST':
                post_data = request.get('postData', '')
                
                print(f"[DEBUG] postData length: {len(post_data)}, first 100 chars: {post_data[:100] if post_data else 'EMPTY'}")
                
                # Record target host from the aura request
                from urllib.parse import urlparse
                parsed_url = urlparse(url)
                self._target_host = parsed_url.netloc
                print(f"[AuthManager] Target host from aura request: {self._target_host}")
                
                # Try to extract Cookie from headers if available
                headers = data.get('params', {}).get('headers', {})
                cookie_header = headers.get('Cookie', '')
                if cookie_header:
                    print(f"[AuthManager] Captured Cookie from headers ({len(cookie_header)} chars)")
                    self._captured_credentials['cookie'] = cookie_header
                
                # If postData is empty or hasPostData is True but postData is missing, get full data
                if not post_data or len(post_data) < 100:
                    print(f"[AuthManager] Getting full postData for request {request_id}")
                    self._send_get_post_data(self._ws, request_id, session_id)
                else:
                    self._extract_from_postdata(post_data)
                    
        elif method == 'Network.requestPostData':
            # Handle response from Network.getRequestPostData
            post_data = data.get('params', {}).get('postData', '')
            if post_data:
                print(f"[AuthManager] Received full postData ({len(post_data)} chars)")
                self._extract_from_postdata(post_data)
                
        elif method == 'Network.requestWillBeSentExtraInfo':
            # Extract full Cookie header from the actual request
            headers = data.get('params', {}).get('headers', {})
            cookie_header = headers.get('Cookie', '')
            
            if cookie_header and '/aura' in data.get('params', {}).get('request', {}).get('url', ''):
                print(f"[AuthManager] Captured full Cookie header from request ({len(cookie_header)} chars)")
                self._captured_credentials['cookie'] = cookie_header
                self._valid_credentials_captured = True
                
        elif method == 'Network.getAllCookies':
            # Handle response from Network.getAllCookies
            result = data.get('result', {})
            cookies = result.get('cookies', [])
            if cookies:
                cookie_string = self._format_cookies(cookies)
                self._captured_credentials['cookie'] = cookie_string
                self._valid_credentials_captured = True
                print(f"[AuthManager] Got {len(cookies)} cookies")
                print(f"[AuthManager] Cookie string length: {len(cookie_string)}")
            else:
                print(f"[AuthManager] Network.getAllCookies returned no cookies")
                
        elif method == 'Runtime.evaluate':
            # Handle response from Runtime.evaluate (fallback extraction)
            result = data.get('result', {}).get('result', {})
            if result.get('type') == 'string':
                try:
                    js_result = json.loads(result.get('value', '{}'))
                    token = js_result.get('token')
                    context = js_result.get('context')
                    cookies = js_result.get('cookies')
                    
                    if token and context:
                        print(f"[AuthManager] Runtime.evaluate: token={token[:20]}...")
                        if cookies:
                            self._captured_credentials = {
                                'aura_token': token,
                                'aura_context': context,
                                'cookie': cookies,
                                'updated_at': datetime.now().isoformat()
                            }
                            self._valid_credentials_captured = True
                            print(f"[AuthManager] Got cookies from Runtime.evaluate")
                        else:
                            self._save_captured_credentials(token, context)
                except Exception as e:
                    print(f"[AuthManager] Error parsing Runtime.evaluate result: {e}")
    
    def _send_get_post_data(self, ws, request_id, session_id):
        """Send Network.getRequestPostData command"""
        params = {"requestId": request_id}
        if session_id:
            params["sessionId"] = session_id
        
        command = {
            "id": 100,  # Use a high ID to avoid conflicts
            "method": "Network.getRequestPostData",
            "params": params
        }
        ws.send(json.dumps(command))
        print(f"[AuthManager] Sent Network.getRequestPostData for {request_id}")
    
    def _extract_from_postdata(self, post_data):
        """Extract aura.token and aura.context from post data using parse_qs"""
        try:
            # Parse as form-urlencoded format
            parsed = parse_qs(post_data)
            
            # Extract aura.token and aura.context directly (they are strings, not JSON)
            aura_token = parsed.get("aura.token", [None])[0]
            aura_context_str = parsed.get("aura.context", [None])[0]
            
            if aura_token and aura_context_str:
                # aura_context is a URL-encoded JSON string, need to decode it first
                from urllib.parse import unquote
                aura_context_str = unquote(aura_context_str)
                
                # Parse as JSON
                aura_context = json.loads(aura_context_str)
                
                print(f"[AuthManager] Captured aura.token: {aura_token[:20]}...")
                print(f"[AuthManager] Captured aura.context keys: {list(aura_context.keys())}")
                self._save_captured_credentials(aura_token, aura_context)
            else:
                print(f"[AuthManager] aura.token or aura.context missing in postData")
                    
        except Exception as e:
            print(f"[AuthManager] Error extracting from postdata: {e}")
    
    def _save_captured_credentials(self, aura_token, aura_context):
        """Save captured credentials and get cookies using Browser-level WebSocket"""
        self._captured_credentials = {
            'aura_token': aura_token,
            'aura_context': aura_context,
            'updated_at': datetime.now().isoformat()
        }
        
        # Get cookies using Browser-level WebSocket
        print("[AuthManager] Getting cookies from Browser-level WebSocket...")
        self._send_get_cookies_with_id()
    
    def _send_get_cookies_with_id(self):
        """Send Storage.getCookies to Browser-level WebSocket for domain-matched cookies"""
        try:
            # Get Browser-level WebSocket URL
            response = requests.get(f"http://127.0.0.1:{self.debug_port}/json/version")
            if response.status_code == 200:
                browser_info = response.json()
                browser_ws_url = browser_info.get('webSocketDebuggerUrl')
                
                if browser_ws_url:
                    print(f"[AuthManager] Connecting to Browser-level WebSocket for domain-matched cookies...")
                    browser_ws = websocket.create_connection(browser_ws_url, timeout=10)
                    
                    self._cookie_request_id = 8888
                    command = {
                        "id": self._cookie_request_id,
                        "method": "Storage.getCookies"
                    }
                    browser_ws.send(json.dumps(command))
                    print(f"[AuthManager] Sent Storage.getCookies to Browser-level WebSocket")
                    
                    # Wait for response
                    start_time = time.time()
                    while time.time() - start_time < 10:
                        try:
                            message = browser_ws.recv()
                            if not message:
                                continue
                            
                            data = json.loads(message)
                            
                            if data.get('id') == self._cookie_request_id:
                                cookies = data.get('result', {}).get('cookies', [])
                                if cookies:
                                    # Filter cookies by target host
                                    if self._target_host:
                                        matched_cookies = self._filter_cookies_by_host(cookies, self._target_host)
                                        print(f"[AuthManager] Filtered {len(matched_cookies)} cookies for host {self._target_host} (from {len(cookies)} total)")
                                        
                                        # Deduplicate by name, keeping most specific domain
                                        deduped_cookies = self._deduplicate_cookies(matched_cookies, self._target_host)
                                        print(f"[AuthManager] After deduplication: {len(deduped_cookies)} cookies")
                                        
                                        if deduped_cookies:
                                            cookie_string = self._format_cookies(deduped_cookies)
                                            self._captured_credentials['cookie'] = cookie_string
                                            self._valid_credentials_captured = True
                                            print(f"[AuthManager] Cookie string length: {len(cookie_string)}")
                                            browser_ws.close()
                                            return
                                        else:
                                            print(f"[AuthManager] No cookies after deduplication")
                                            browser_ws.close()
                                            return
                                    else:
                                        print(f"[AuthManager] No target host recorded, using all Salesforce cookies")
                                        sf_cookies = [c for c in cookies if 
                                                    '.my.salesforce.com' in c.get('domain', '') or 
                                                    '.lightning.force.com' in c.get('domain', '')]
                                        if sf_cookies:
                                            cookie_string = self._format_cookies(sf_cookies)
                                            self._captured_credentials['cookie'] = cookie_string
                                            self._valid_credentials_captured = True
                                            print(f"[AuthManager] Got {len(sf_cookies)} Salesforce cookies (fallback)")
                                            browser_ws.close()
                                            return
                                else:
                                    print(f"[AuthManager] No cookies found")
                                    browser_ws.close()
                                    return
                                    
                        except Exception as e:
                            time.sleep(0.1)
                            continue
                    
                    browser_ws.close()
                    print(f"[AuthManager] Timeout waiting for Browser-level cookie response")
            else:
                print(f"[AuthManager] Failed to get Browser WebSocket URL")
        except Exception as e:
            print(f"[AuthManager] Error getting Browser-level cookies: {e}")
    
    def _filter_cookies_by_host(self, cookies, target_host):
        """Filter cookies that apply to the target host"""
        matched = []
        for cookie in cookies:
            domain = cookie.get('domain', '')
            
            # Exact match
            if domain == target_host:
                matched.append(cookie)
                continue
            
            # Parent domain match (e.g., .lightning.force.com matches xxx.lightning.force.com)
            if domain.startswith('.') and target_host.endswith(domain):
                matched.append(cookie)
                continue
            
            # Check if cookie domain is a subdomain of target
            if target_host.startswith(domain) and domain:
                matched.append(cookie)
                continue
        
        return matched
    
    def _deduplicate_cookies(self, cookies, target_host):
        """Deduplicate cookies by name, keeping most specific domain match"""
        cookie_dict = {}
        
        for cookie in cookies:
            name = cookie.get('name')
            domain = cookie.get('domain', '')
            
            # Calculate domain specificity score
            if domain == target_host:
                score = 3  # Exact match
            elif domain.startswith('.') and target_host.endswith(domain):
                score = 2  # Parent domain match
            else:
                score = 1  # Subdomain match
            
            # Keep cookie with highest specificity score
            if name not in cookie_dict or score > cookie_dict[name]['score']:
                cookie_dict[name] = {'cookie': cookie, 'score': score}
        
        return [item['cookie'] for item in cookie_dict.values()]
    
    def _wait_for_cookie_response(self, timeout=10):
        """Wait for cookie response with matching id"""
        start_time = time.time()
        while time.time() - start_time < timeout:
            try:
                message = self._ws.recv()
                if not message:
                    continue
                
                data = json.loads(message)
                
                # Check if this is the response we're waiting for
                if data.get('id') == self._cookie_request_id:
                    cookies = data.get('result', {}).get('cookies', [])
                    if cookies:
                        # Filter Salesforce-related cookies
                        sf_cookies = [c for c in cookies if 
                                    '.salesforce.com' in c.get('domain', '') or 
                                    '.force.com' in c.get('domain', '')]
                        
                        if sf_cookies:
                            cookie_string = self._format_cookies(sf_cookies)
                            self._captured_credentials['cookie'] = cookie_string
                            self._valid_credentials_captured = True
                            print(f"[AuthManager] Got {len(sf_cookies)} Salesforce cookies (total: {len(cookies)})")
                            return True
                        else:
                            print(f"[AuthManager] No Salesforce cookies found")
                            return False
                    else:
                        print(f"[AuthManager] Cookie response has no cookies")
                        return False
                        
            except websocket.WebSocketTimeoutException:
                continue
            except Exception as e:
                print(f"[AuthManager] Error waiting for cookie response: {e}")
                time.sleep(0.1)
                continue
        
        print(f"[AuthManager] Timeout waiting for cookie response")
        return False
    
    def _try_runtime_extract(self):
        """Extract credentials via Runtime.evaluate including cookies"""
        js_code = """
        (function() {
            const token = window.$A && window.$A.clientService ? window.$A.clientService.Ac : null;
            const context = window.$A && window.$A.getContext ? window.$A.getContext() : null;
            
            // Get cookies from document
            const cookies = document.cookie;
            
            return JSON.stringify({
                token: token,
                context: context,
                cookies: cookies
            });
        })()
        """
        command = {
            "id": 102,
            "method": "Runtime.evaluate",
            "params": {
                "expression": js_code,
                "returnByValue": True
            }
        }
        self._ws.send(json.dumps(command))
        print("[AuthManager] Sent Runtime.evaluate for full extraction")
    
    def _format_cookies(self, cookies):
        """Format cookies into Cookie header string"""
        cookie_pairs = []
        for cookie in cookies:
            cookie_pairs.append(f"{cookie['name']}={cookie['value']}")
        return '; '.join(cookie_pairs)
    
    def _save_credentials(self, credentials):
        """Save credentials to auth_cache.json"""
        with open(self.auth_cache_file, 'w') as f:
            json.dump(credentials, f, indent=2)
        print(f"[AuthManager] Credentials saved to {self.auth_cache_file}")
    
    def load_credentials(self):
        """Load credentials from auth_cache.json"""
        if os.path.exists(self.auth_cache_file):
            with open(self.auth_cache_file, 'r') as f:
                return json.load(f)
        return None
    
    def is_credentials_expired(self, credentials):
        """Check if credentials are expired (older than 2 hours)"""
        if not credentials:
            return True
        
        updated_at = credentials.get('updated_at')
        if not updated_at:
            return True
        
        try:
            updated_time = datetime.fromisoformat(updated_at)
            age_hours = (datetime.now() - updated_time).total_seconds() / 3600
            return age_hours > 2
        except:
            return True

if __name__ == "__main__":
    import sys
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    
    manager = AuthManager()
    
    print("=== Testing Auth Manager ===")
    
    if manager.ensure_debug_edge():
        print("OK Edge debug port ready")
    
    if manager.refresh_auth():
        print("OK Authentication refreshed successfully")
        
        creds = manager.load_credentials()
        if creds:
            print("OK Credentials loaded")
            print(f"  - Updated at: {creds.get('updated_at')}")
            print(f"  - Aura token: {creds.get('aura_token', '')[:50]}...")
        else:
            print("FAIL Failed to load credentials")
    else:
        print("FAIL Failed to refresh authentication")
