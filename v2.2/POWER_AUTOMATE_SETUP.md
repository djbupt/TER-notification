# Power Automate Flow Setup Guide

## Overview

This system uses Microsoft Power Automate to send notifications to Teams. The Python script:
1. Groups cases by product (NWR, AVAMAR, VXR)
2. Sends separate JSON payloads for each product to their respective Power Automate flows
3. Each Power Automate flow formats and posts the message to its designated Teams channel

## Testing Phase (Current)

For testing, all products route to a single Power Automate flow (test channel).

### Step 1: Create One Power Automate Flow

1. Go to [Power Automate](https://make.powerautomate.com)
2. Create a new **Instant cloud flow**
3. Choose **"When a HTTP request is received"** as the trigger
4. Copy the generated HTTP POST URL
5. Add an action to post to Teams (e.g., "Post a message in a chat or channel")
6. Configure the Teams message to post to the **test channel**
7. Save the flow

### Step 2: JSON Payload Format

The Python script sends the following JSON payload for each product:

```json
{
  "timestamp": "2026-12-11T10:00:00",
  "product": "AVAMAR",
  "total_cases": 1,
  "report_url": "https://...",
  "cases": [
    {
      "case_number": "235259229",
      "product": "AVAMAR",
      "severity": "High",
      "is_critical": true,
      "case_title": "Avamar server issue",
      "ter_target": "12/11/2026, 1:00 PM"
    }
  ]
}
```

### Step 3: Update config.json

```json
{
  "notification": {
    "power_automate_urls": {
      "nwr": "",
      "avamar": "",
      "vxr": "",
      "test": "YOUR_POWER_AUTOMATE_URL_HERE"
    },
    "enable_teams": true
  }
}
```

## Production Phase (Future)

Create separate flows for NWR, AVAMAR, VXR channels and update config.json with all three URLs.

## How Multiple Cases Are Handled

**Testing Phase:** All cases go to one flow → one message in test channel
**Production Phase:** Cases grouped by product → separate flows → separate channels

## Testing

```powershell
python agent_teams_notification.py
```
