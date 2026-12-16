"""
Notification Agent
Sends email and Teams notifications for new cases
"""

import json
import subprocess
from datetime import datetime
from agent_teams_notification import TeamsNotificationAgent

class NotificationAgent:
    def __init__(self, config):
        self.config = config
        self.email_to = config['notification']['email_to']
        self.email_subject_prefix = config['notification']['email_subject_prefix']
        self.enable_email = config['notification'].get('enable_email', True)
        self.enable_teams = config['notification'].get('enable_teams', False)

        # Initialize Teams notification agent
        self.teams_agent = TeamsNotificationAgent(config)

    def notify(self, new_cases):
        """
        Send notifications for new cases (email and/or Teams)
        Returns: Boolean indicating overall success
        """
        print(f"[{datetime.now().isoformat()}] Notification Agent: Preparing notification for {len(new_cases)} new cases...")

        if not new_cases:
            print(f"[{datetime.now().isoformat()}] Notification Agent: No new cases to notify")
            return True

        success = True

        # Send email notification
        if self.enable_email:
            email_success = self._send_email(new_cases)
            success = success and email_success
        else:
            print(f"[{datetime.now().isoformat()}] Notification Agent: Email notification disabled")

        # Send Teams notification
        if self.enable_teams:
            teams_success = self.teams_agent.notify(new_cases)
            success = success and teams_success
        else:
            print(f"[{datetime.now().isoformat()}] Notification Agent: Teams notification disabled")

        return success

    def _send_email(self, new_cases):
        """Send email notification"""
        try:
            # Build email body
            subject = f"{self.email_subject_prefix} - {len(new_cases)} new cases found"
            body = self._build_email_body(new_cases)

            # Send email using Outlook
            ps_script = self._build_outlook_script(subject, body)

            result = subprocess.run(
                ["powershell", "-Command", ps_script],
                capture_output=True,
                text=True,
                timeout=30
            )

            if result.returncode == 0:
                print(f"[{datetime.now().isoformat()}] Notification Agent: Email sent successfully")
                return True
            else:
                print(f"[{datetime.now().isoformat()}] Notification Agent: Email send failed - {result.stderr}")
                return False

        except Exception as e:
            print(f"[{datetime.now().isoformat()}] Notification Agent: Email error - {e}")
            return False

    def _build_email_body(self, new_cases):
        """Build email body"""
        body = f"The following new China-related cases were found in the Salesforce report:\n\n"
        body += f"Total New Cases: {len(new_cases)}\n"
        body += f"Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n"

        for i, case in enumerate(new_cases, 1):
            body += f"Case {i}:\n"
            body += f"  Case Number: {case['case_number']}\n"
            body += f"  Product Name: {case['product_name']}\n"
            body += f"  Case Title: {case['subject']}\n"
            body += f"  Priority: {case['priority']}\n"
            body += f"  TER Target Time: {case['ter_target_time']}\n"
            body += f"  Queue: {case['owner']}\n"
            body += f"  Country: {case['country_code']}\n"
            body += f"  Filter Reason: {', '.join(case.get('filter_reason', []))}\n"
            body += "\n---\n\n"

        body += f"\nReport URL: {self.config['salesforce']['report_url']}"
        return body

    def _build_outlook_script(self, subject, body):
        """Build PowerShell script to send email via Outlook"""
        ps_script = f"""
$EMAIL_TO = "{self.email_to}"
$outlook = New-Object -ComObject Outlook.Application
$mail = $outlook.CreateItem(0)
$mail.Subject = "{subject}"
$mail.To = $EMAIL_TO
$mail.Body = "{body.replace(chr(34), chr(34)+chr(34))}"
$mail.Send()
$outlook.Quit()
[System.Runtime.Interopservices.Marshal]::ReleaseComObject($outlook) | Out-Null
"""
        return ps_script

if __name__ == "__main__":
    # Test the agent
    with open("config.json", "r") as f:
        config = json.load(f)

    agent = NotificationAgent(config)

    # Test with some cases
    test_cases = [
        {
            "case_number": "235259229",
            "product_name": "Avamar Server",
            "subject": "test",
            "priority": "Medium",
            "ter_target_time": "12/11/2026, 1:00 PM",
            "owner": "AP.DB.HES.ZH.BLND.AVAMR",
            "country_code": "-",
            "filter_reason": ["China queue"]
        }
    ]

    success = agent.notify(test_cases)
    print(f"Notification sent: {success}")
