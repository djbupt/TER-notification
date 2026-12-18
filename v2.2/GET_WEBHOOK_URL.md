# How to Get Teams Webhook URL

## Step 1: Open the Test Channel

Navigate to the test channel in Teams:
- Team: Brightway
- Channel: test

Or use the link you provided:
```
https://teams.microsoft.com/l/channel/19%3A93861acff46f4be7a07fef4254401102%40thread.tacv2/test?groupId=f49e3790-ac18-46e8-97d1-8c31eee33337&tenantId=945c199a-83a2-4e80-9f8c-5a91be5752dd
```

## Step 2: Add Incoming Webhook

1. Click the **"..."** (more options) next to the channel name "test"
2. Select **"Connectors"**
3. Search for **"Incoming Webhook"**
4. Click **"Configure"**

## Step 3: Configure the Webhook

1. Give it a name, e.g., "Salesforce Monitor Test"
2. Optionally upload an image
3. Click **"Create"**

## Step 4: Copy the Webhook URL

After creation, you'll see a webhook URL that looks like:
```
https://outlook.office.com/webhook/xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx@xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx/IncomingWebhook/xxxxxxxxxxxxxxxxxxxxxxxxxxxxx/xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx
```

**Copy this URL** - this is what you need to paste into config.json.

## Step 5: Update config.json

Open `config.json` and paste the webhook URL:

```json
{
  "notification": {
    "teams_webhooks": {
      "nwr": "",
      "avamar": "",
      "vxr": "",
      "test": "PASTE_YOUR_WEBHOOK_URL_HERE"
    },
    "enable_teams": true
  }
}
```

## Current Behavior (Testing Phase)

- All products (NWR, AVAMAR, VXR) will be routed to the **test channel**
- This is controlled by the code: if `test` webhook is configured, all products route to test

## Future Behavior (Production)

When you're ready to use separate channels:

1. Create webhooks in NWR, AVAMAR, and VXR channels
2. Update config.json with all three webhook URLs
3. Remove or leave empty the `test` webhook URL
4. Cases will automatically route to their respective product channels

## Troubleshooting

### Can't find "Connectors"
- Make sure you have permission to add connectors to the channel
- Contact your Teams administrator if needed

### Webhook not working
- Verify the webhook URL is complete (no missing characters)
- Check that the webhook is still active in Teams
- Try recreating the webhook

### Need to change webhook
- You can create a new webhook anytime
- Just update the URL in config.json
- Old webhooks will continue to work until deleted from Teams
