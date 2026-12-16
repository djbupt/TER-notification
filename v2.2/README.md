# Salesforce Monitor v2.2 - Multi-Agent Architecture with Auto-Auth Refresh

## Architecture Overview

This version uses a multi-agent architecture with automatic session authentication and refresh.

### Agents

1. **Data Collector Agent** (`agent_data_collector.py`)
   - Fetches raw data from Salesforce API
   - Auto-refreshes authentication when expired
   - Output: Raw JSON data

2. **Data Processor Agent** (`agent_data_processor.py`)
   - Filters China-related cases
   - Parses and formats data
   - Output: Processed case list

3. **Case Tracker Agent** (`agent_case_tracker.py`)
   - Maintains known case list
   - Detects new cases (by comparing case numbers)
   - Output: New case list

4. **Notification Agent** (`agent_notification.py`)
   - Sends email notifications (via Outlook)
   - Sends Teams notifications (via Power Automate)
   - Output: Send result

5. **Teams Notification Agent** (`agent_teams_notification.py`)
   - Specialized agent for Teams notifications
   - Routes to different channels based on product
   - Output: Send result

6. **Auth Manager** (`auth_manager.py`) - NEW
   - Automatic session authentication via CDP
   - Auto-refresh when credentials expire
   - Uses Edge browser with debug port

7. **Orchestrator Agent** (`agent_orchestrator.py`)
   - Coordinates all agents
   - Manages the loop (every 5 minutes)
   - Logs activities

## New Feature: Automatic Authentication Refresh

### How It Works

1. **First Run (SSO Login Required)**
   - System starts Edge browser with debug port
   - Opens Salesforce report page
   - User completes enterprise SSO login (keep me signed in)
   - AuthManager captures credentials via CDP
   - Credentials saved to `auth_cache.json`

2. **Subsequent Runs**
   - Data Collector reads from `auth_cache.json`
   - If credentials expired (>2 hours), auto-refresh via CDP
   - If refresh fails, manual intervention alert sent

3. **Auto-Retry on Session Expiry**
   - When API returns 401 or invalidSession
   - Auto-refresh credentials
   - Retry data collection (max 1 retry)

### First-Time Setup

1. **Install Dependencies**
   ```powershell
   pip install websocket-client
   ```

2. **Run Initial Setup**
   ```powershell
   python auth_manager.py
   ```
   - This will start Edge browser
   - Complete SSO login in the browser window
   - Credentials will be automatically captured and saved

3. **Start Monitoring**
   ```powershell
   python agent_orchestrator.py
   ```

### Manual Authentication Update (Fallback)

If auto-refresh fails, manually update `auth_cache.json`:
1. Open Salesforce report in browser
2. F12 → Network tab
3. Find `/aura` request
4. Copy Cookie, aura.token, aura.context
5. Update `auth_cache.json`

## Configuration

- `config.json`: Shared configuration
- `auth_cache.json`: Auto-refreshed authentication (NEW)
- `salesforce_auth.json`: Manual authentication fallback
- `known_cases.json`: Tracked cases
- `salesforce_cases.json`: Output data
- `logs/`: Log files
- `edge_profile/`: Edge browser profile (independent)

## Quick Start

### 1. Initial Authentication Setup
```powershell
cd "C:\Users\JaneJing_Deng\OneDrive - Dell Technologies\Devin\sf_monitor\v2.2"
python auth_manager.py
```

### 2. Test All Agents
```powershell
python test_agents.py
```

### 3. Start Orchestrator
```powershell
python agent_orchestrator.py
```

## Key Differences from v2.1

### v2.1
- Manual authentication update required
- Daily manual intervention
- No auto-refresh mechanism

### v2.2
- Automatic authentication refresh via CDP
- Self-healing on session expiry
- Minimal manual intervention required
