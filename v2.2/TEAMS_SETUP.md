# Teams Notification Setup Guide (Free - Incoming Webhook)

## Overview

This system uses **Teams Incoming Webhook** (free, no premium license required) to send notifications to Teams.

## Testing Phase (Current)

For testing, all products route to a single Teams channel (test).

### Step 1: Create Incoming Webhook in Test Channel

1. Open Teams and navigate to **Brightway → test** channel
2. Click the **"..."** (more options) next to the channel name
3. Select **"Connectors"**
4. Search for **"Incoming Webhook"**
5. Click **"Configure"**
6. Give it a name (e.g., "Salesforce Monitor Test")
7. Optionally upload an image
8. Click **"Create"**
9. Copy the webhook URL (it looks like: `https://outlook.office.com/webhook/...`)

### Step 2: Update config.json

Open `config.json` and update the notification section:

```json
{
  "notification": {
    "teams_webhooks": {
      "nwr": "",
      "avamar": "",
      "vxr": "",
      "test": "PASTE_YOUR_TEST_WEBHOOK_URL_HERE"
    },
    "enable_teams": true
  }
}
```

**Behavior:** When `test` webhook is configured, all products (NWR, AVAMAR, VXR) will route to this single channel.

### Step 3: Test

```powershell
python agent_teams_notification.py
```

## Production Phase (Future)

When ready to use separate channels for each product:

### Step 1: Create Incoming Webhooks in Product Channels

Create webhooks in:
- **NWR Channel**: For NetWorker cases
- **AVAMAR Channel**: For Avamar cases
- **VXR Channel**: For VXR cases

Follow the same steps as above for each channel.

### Step 2: Update config.json

```json
{
  "notification": {
    "teams_webhooks": {
      "nwr": "YOUR_NWR_WEBHOOK_URL",
      "avamar": "YOUR_AVAMAR_WEBHOOK_URL",
      "vxr": "YOUR_VXR_WEBHOOK_URL",
      "test": ""
    },
    "enable_teams": true
  }
}
```

**Behavior:** When product-specific webhooks are configured and `test` is empty, cases will route to their respective channels.

## How Multiple Cases Are Handled

**Testing Phase:** All cases go to one webhook → one message in test channel
**Production Phase:** Cases grouped by product → separate webhooks → separate channels

## Message Format

The Teams notification will include:

- **Title**: 🚨 New China Cases Alert - X new cases found (PRODUCT)
- **Text**: Timestamp and summary
- **Facts**: Case details in format:
  - Case number: xxx, Severity: xxx, Case title: xxx, TER target: <target time>
- **Severity Highlighting**:
  - S1/Critical/High: Case number bold, red theme color
  - Normal: Orange theme color
- **Action Button**: "View Report" link to Salesforce

## Troubleshooting

### Can't find "Connectors"
- Make sure you have permission to add connectors to the channel
- Contact your Teams administrator if needed

### Webhook not working
- Verify the webhook URL is complete
- Check that the webhook is still active in Teams
- Try recreating the webhook

### Cases not routing to correct channel
- Check the queue name and product name in the case data
- Verify the product mapping in `agent_teams_notification.py`
- Check logs to see which product was detected
