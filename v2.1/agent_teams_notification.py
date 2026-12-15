"""
Teams Notification Agent
Sends notifications via Power Automate HTTP trigger (created from Teams)
Routes cases to different flows based on product
"""

import requests
import json
from datetime import datetime

class TeamsNotificationAgent:
    def __init__(self, config):
        self.config = config
        self.webhooks = config.get('notification', {}).get('teams_webhooks', {})

        # Product mapping based on queue names
        self.product_mapping = {
            'nwr': ['NWR', 'NetWorker'],
            'avamar': ['AVAMAR', 'AVAMR', 'Avamar'],
            'vxr': ['VXR', 'VxRail']  # 添加VxRail
        }

    def notify(self, new_cases):
        """
        Send notification via Power Automate HTTP trigger
        Groups cases by product and sends separate notifications for each product
        Returns: Boolean indicating overall success
        """
        print(f"[{datetime.now().isoformat()}] Teams Notification: Preparing notification for {len(new_cases)} new cases...")

        if not new_cases:
            print(f"[{datetime.now().isoformat()}] Teams Notification: No new cases to notify")
            return True

        # Group cases by product
        cases_by_product = self._group_cases_by_product(new_cases)

        # Send notification for each product
        overall_success = True
        for product, cases in cases_by_product.items():
            if not cases:
                continue

            # Get webhook URL for this product
            webhook_url = self._get_webhook_url(product)

            if not webhook_url:
                print(f"[{datetime.now().isoformat()}] Teams Notification: No webhook URL for product '{product}', skipping {len(cases)} cases")
                continue

            try:
                # Build JSON payload for Power Automate
                payload = self._build_payload(cases, product)

                # Send to Power Automate (disable SSL verification for self-signed certificates)
                response = requests.post(
                    webhook_url,
                    json=payload,
                    headers={'Content-Type': 'application/json'},
                    timeout=30,
                    verify=False
                )

                if response.status_code in [200, 202]:
                    print(f"[{datetime.now().isoformat()}] Teams Notification: Successfully sent {len(cases)} {product.upper()} cases")
                else:
                    print(f"[{datetime.now().isoformat()}] Teams Notification: Failed to send {product.upper()} - Status {response.status_code}")
                    overall_success = False

            except Exception as e:
                print(f"[{datetime.now().isoformat()}] Teams Notification: Error sending {product.upper()} - {e}")
                overall_success = False

        return overall_success

    def _group_cases_by_product(self, cases):
        """Group cases by product based on queue or product name"""
        grouped = {'nwr': [], 'avamar': [], 'vxr': [], 'test': []}

        for case in cases:
            product = self._detect_product(case)
            grouped[product].append(case)

        return grouped

    def _get_webhook_url(self, product):
        """Get webhook URL for a product"""
        # First, check if product-specific webhook is configured
        if self.webhooks.get(product):
            return self.webhooks[product]
        
        # Otherwise, if test webhook is configured, use it as fallback
        if self.webhooks.get('test'):
            return self.webhooks['test']
        
        # No webhook configured
        return ''

    def _detect_product(self, case):
        """Detect product from queue or product name"""
        queue = case.get('owner', '').upper()
        product_name = case.get('product_name', '').upper()

        for product, keywords in self.product_mapping.items():
            for keyword in keywords:
                if keyword in queue or keyword in product_name:
                    return product

        return 'test'

    def _build_payload(self, cases, product):
        """Build Adaptive Card payload for Power Automate"""
        # Process cases with severity highlighting
        has_critical = any(
            case.get('priority', '').upper() in ['S1', 'CRITICAL', 'HIGH']
            for case in cases
        )
        theme_color = "FF0000" if has_critical else "FFA500"

        # Build case details as text blocks (single column)
        case_blocks = []
        for case in cases:
            priority = case.get('priority', '').upper()
            is_critical = priority in ['S1', 'CRITICAL', 'HIGH']

            # Format case number (bold if critical)
            case_number = case['case_number']
            if is_critical:
                case_number = f"**{case_number}**"

            # Build case text with TER target on new line
            case_text = f"Product: {case.get('product_name', 'N/A')}\nCase number: {case_number}, Severity: {case.get('priority', 'N/A')}, Case title: {case.get('subject', 'N/A')}\nTER target: {case.get('ter_target_time', 'N/A')}"

            case_blocks.append({
                "type": "TextBlock",
                "text": case_text,
                "wrap": True
            })

        # Build Adaptive Card
        adaptive_card = {
            "type": "AdaptiveCard",
            "body": [
                {
                    "type": "TextBlock",
                    "text": f"🚨 New CN Case Alert - {len(cases)} SR",
                #    "size": "Large",
                    "weight": "Bolder",
                    "color": "Attention"
                },
                #{
                #    "type": "TextBlock",
                #    "text": f"The following new China-related cases were detected at {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
                #    "wrap": True
               #},
            ] + case_blocks,
            "$schema": "http://adaptivecards.io/schemas/adaptive-card.json",
            "version": "1.2"
        }

        # Build payload for Power Automate
        payload = {
            "type": "message",
            "attachments": [
                {
                    "contentType": "application/vnd.microsoft.card.adaptive",
                    "content": adaptive_card
                }
            ]
        }

        return payload

if __name__ == "__main__":
    with open("config.json", "r") as f:
        config = json.load(f)

    agent = TeamsNotificationAgent(config)

    test_cases = [
        {
            "case_number": "235259229",
            "subject": "Avamar server issue",
            "priority": "High",
            "owner": "AP.DB.HES.ZH.BLND.AVAMR",
            "product_name": "Avamar Server",
            "ter_target_time": "12/11/2026, 1:00 PM"
        }
    ]

    success = agent.notify(test_cases)
    print(f"Teams notification sent: {success}")
