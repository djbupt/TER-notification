# Salesforce Monitor v2.1 - Multi-Agent Architecture

## Architecture Overview

This version uses a multi-agent architecture to modularize the monitoring system.

### Agents

1. **Data Collector Agent** (`agent_data_collector.py`)
   - Fetches raw data from Salesforce API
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
   - Sends Teams notifications (via Incoming Webhook)
   - Supports both email and Teams simultaneously
   - Output: Send result

5. **Teams Notification Agent** (`agent_teams_notification.py`)
   - Specialized agent for Teams notifications
   - Sends adaptive cards to Teams
   - Includes direct link to Salesforce report
   - Output: Send result

5. **Orchestrator Agent** (`agent_orchestrator.py`)
   - Coordinates all agents
   - Manages the loop (every 5 minutes)
   - Logs activities

## Data Flow

```
Orchestrator (every 5 min)
    ↓
Data Collector → Raw Data
    ↓
Data Processor → Processed Cases
    ↓
Case Tracker → New Cases
    ↓
Notification Agent → Email Sent
```

## Benefits

- Single Responsibility: Each agent does one thing
- Independent Testing: Each agent can be tested separately
- Easy to Extend: Add new agents (e.g., Slack notification)
- Easy to Replace: Replace one agent without affecting others

## Configuration

- `config.json`: Shared configuration
- `salesforce_auth.json`: Authentication configuration
- `known_cases.json`: Tracked cases (maintained by Case Tracker)
- `salesforce_cases.json`: Output data (all China-related cases)
- `logs/`: Log files for each agent

### Configuring Teams Notification

To enable Teams notifications, see [GET_WEBHOOK_URL.md](GET_WEBHOOK_URL.md) for detailed instructions on how to get the webhook URL.

#### Current Setup (Testing Phase)

For testing, all products are routed to a single test channel:

1. Create an Incoming Webhook in the **Brightway → test** channel
2. Copy the webhook URL
3. Update `config.json`:
   ```json
   "notification": {
     "teams_webhooks": {
       "nwr": "",
       "avamar": "",
       "vxr": "",
       "test": "PASTE_YOUR_TEST_WEBHOOK_URL_HERE"
     },
     "enable_teams": true
   }
   ```
4. Restart the orchestrator

**Note:** When `test` webhook is configured, all products (NWR, AVAMAR, VXR) will route to the test channel.

#### Future Setup (Production)

When ready to use separate channels:

1. Create Incoming Webhooks in NWR, AVAMAR, and VXR channels
2. Update `config.json` with all three webhook URLs
3. Remove or leave empty the `test` webhook URL
4. Cases will automatically route to their respective product channels

## Quick Start

### 1. Test All Agents
```powershell
cd "C:\Users\JaneJing_Deng\OneDrive - Dell Technologies\Devin\sf_monitor\v2.1"
python test_agents.py
```

### 2. Start Orchestrator (Full Monitoring)
```powershell
cd "C:\Users\JaneJing_Deng\OneDrive - Dell Technologies\Devin\sf_monitor\v2.1"
python agent_orchestrator.py
```

Or use the batch file:
```cmd
start_orchestrator.bat
```

### 3. Start Orchestrator in Background (No Window)
```powershell
Start-Process -FilePath 'C:\Users\JaneJing_Deng\AppData\Local\Programs\Python\Python314\pythonw.exe' -ArgumentList 'C:\Users\JaneJing_Deng\OneDrive - Dell Technologies\Devin\sf_monitor\v2.1\agent_orchestrator.py' -WorkingDirectory 'C:\Users\JaneJing_Deng\OneDrive - Dell Technologies\Devin\sf_monitor\v2.1'
```

## Key Differences from v2

### v2 (Single Script)
- All logic in one script
- Monolithic, hard to test individual components
- Difficult to extend or modify

### v2.1 (Multi-Agent)
- Modular, each agent has a single responsibility
- Easy to test each agent independently
- Easy to add new features (e.g., Slack notification, database storage)
- Better error handling and logging

## Manual Update Frequency

### Authentication (cookie, aura.token, aura.context)
- **Frequency**: Weekly or bi-weekly (when session expires)
- **Trigger**: 401 error
- **Update Method**: Copy from browser F12 Network tab

### Report Metadata
- **Frequency**: Rarely (only when report definition changes)
- **Trigger**: Report filter changes
- **Update Method**: Copy from browser F12 Network tab

## Email Notification

- **Recipient**: janejing.deng@dellteam.com
- **Subject**: Salesforce China Cases Alert [v2.1] - X new cases found
- **Content**: Only new cases (not all cases in queue)

## Teams Notification

- **Format**: Adaptive Card with case details
- **Content**: Case number, severity, case title, TER target time
- **Product Routing**: Automatically routes to NWR/AVAMAR/VXR channels based on queue or product name
- **Severity Highlighting**:
  - S1/Critical/High: Case number bold, red theme color
  - Normal: Orange theme color
- **Action**: Direct link to Salesforce report

**Message Format:**
```
Case number: xxx, Severity: xxx, Case title: xxx, TER target: <target time>
```

You can enable both email and Teams notifications simultaneously by setting both `enable_email` and `enable_teams` to `true` in config.json.

## Filter Conditions

- **Queues**: AP.DB.HES.DPD.ZH.BLND.NWR, AP.DB.HES.ZH.BLND.AVAMR, AP.DB.TSB.ENT.OM.ZH.BLND.VXR, AP.DB.HES.ZH.BLND.PUSH.VXR
- **Countries**: CN, HK, TW, MO (China, Hong Kong, Taiwan, Macao)
- **Keywords**: CN, Chinese, CHINESE, GC only
- **Milestone**: timely engagement rate
