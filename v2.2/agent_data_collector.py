"""
Data Collector Agent
Fetches raw data from Salesforce API
"""

import json
import requests
from datetime import datetime
import os
from auth_manager import AuthManager

class DataCollectorAgent:
    def __init__(self, config):
        self.config = config
        self.auth_manager = AuthManager()
        self.auth_config = self._load_auth_config()
        self.retry_count = 0
        self.max_retries = 1

    def _load_auth_config(self):
        """Load authentication configuration from auth_cache.json or salesforce_auth.json"""
        # Try auth_cache.json first (auto-refreshed)
        if os.path.exists("auth_cache.json"):
            with open("auth_cache.json", 'r') as f:
                return json.load(f)
        
        # Fallback to salesforce_auth.json
        auth_path = self.config['paths']['auth_config']
        if os.path.exists(auth_path):
            with open(auth_path, 'r') as f:
                return json.load(f)
        
        return None

    def collect(self):
        """
        Collect raw data from Salesforce API with auto-retry on auth expiry
        Returns: Raw JSON data
        """
        print(f"[{datetime.now().isoformat()}] Data Collector: Starting data collection...")

        # Check if credentials need refresh
        if self.auth_manager.is_credentials_expired(self.auth_config):
            print(f"[{datetime.now().isoformat()}] Data Collector: Credentials expired, refreshing...")
            if self.auth_manager.refresh_auth():
                self.auth_config = self.auth_manager.load_credentials()
                self.retry_count = 0
            else:
                print(f"[{datetime.now().isoformat()}] Data Collector: Failed to refresh credentials")
                return None

        # Prepare request
        url = "https://dellservices.lightning.force.com/aura"
        headers = {
            "Cookie": self.auth_config['cookie'],
            "Content-Type": "application/json"
        }

        # Build message (use random action_id like v2)
        import random
        action_id = f"{random.randint(1000, 9999)};a"
        
        message = {
            "actions": [{
                "id": action_id,
                "descriptor": "serviceComponent://ui.analytics.reporting.runpage.ReportPageController/ACTION$runReport",
                "callingDescriptor": "UNKNOWN",
                "params": {
                    "reportId": self.config['salesforce']['report_id'],
                    "reportMetadata": json.dumps(self._get_report_metadata()),
                    "isPreview": False,
                    "createReportInstance": False,
                    "fastCsv": False,
                    "requestOrigin": "rpgd",
                    "includeChartData": False,
                    "skipReportResult": False,
                    "skipRocs": False
                },
                "storable": True
            }]
        }

        headers = {
            "Cookie": self.auth_config['cookie'],
            "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
            "Accept": "*/*",
            "Origin": "https://dellservices.lightning.force.com",
            "Referer": f"https://dellservices.lightning.force.com/lightning/r/Report/{self.config['salesforce']['report_id']}/view?queryScope=userFolders",
        }

        form_data = {
            "message": json.dumps(message),
            "aura.context": json.dumps(self.auth_config['aura_context']),
            "aura.pageURI": f"/lightning/r/Report/{self.config['salesforce']['report_id']}/view?queryScope=userFolders",
            "aura.token": self.auth_config['aura_token']
        }

        try:
            response = requests.post(url, headers=headers, data=form_data, timeout=30)
            print(f"[{datetime.now().isoformat()}] Data Collector: API call status {response.status_code}")

            if response.status_code == 200:
                raw_data = response.json()
                print(f"[{datetime.now().isoformat()}] Data Collector: Data collection successful")
                self.retry_count = 0  # Reset retry count on success
                return raw_data
            elif response.status_code == 401 or 'invalidSession' in response.text.lower():
                print(f"[{datetime.now().isoformat()}] Data Collector: Session expired")
                if self.retry_count < self.max_retries:
                    self.retry_count += 1
                    print(f"[{datetime.now().isoformat()}] Data Collector: Auto-refreshing credentials (retry {self.retry_count}/{self.max_retries})")
                    if self.auth_manager.refresh_auth():
                        self.auth_config = self.auth_manager.load_credentials()
                        return self.collect()  # Retry collection
                    else:
                        print(f"[{datetime.now().isoformat()}] Data Collector: Failed to refresh credentials")
                        return None
                else:
                    print(f"[{datetime.now().isoformat()}] Data Collector: Max retries exceeded")
                    return None
            else:
                print(f"[{datetime.now().isoformat()}] Data Collector: API call failed with status {response.status_code}")
                print(f"[{datetime.now().isoformat()}] Data Collector: Response: {response.text[:200]}")
                return None
        except Exception as e:
            print(f"[{datetime.now().isoformat()}] Data Collector: Exception - {e}")
            return None

    def _get_report_metadata(self):
        """Get report metadata configuration"""
        return {
            "reportMetadata": {
                "aggregates": ["s!IS_VIOLATED", "RowCount"],
                "chart": None,
                "crossFilters": [],
                "currency": "USD",
                "dashboardSetting": None,
                "description": None,
                "detailColumns": [
                    "CASE_NUMBER", "Case.Product_Name__c", "STATUS", "PRIORITY",
                    "ORIGIN", "SUBJECT", "CREATED_DATE", "MT.NAME", "CM.TARGET_DATE",
                    "CM.COMPLETION_DATE", "IS_VIOLATED", "Case.DSE_Enabled__c",
                    "OWNER", "ACCOUNT.COUNTRY_CODE", "Case.Esc_Controlled_Support_Country__c"
                ],
                "developerName": "GC_TER_report_for_Avamar_IDPA_NW_VXR",
                "division": None,
                "folderId": "00l2R000001JKurQAG",
                "groupingsAcross": [],
                "groupingsDown": [],
                "hasDetailRows": True,
                "hasRecordCount": True,
                "historicalSnapshotDates": [],
                "id": self.config['salesforce']['report_id'],
                "name": "GC TER report for Avamar/IDPA/NW/VXR",
                "paletteColors": ["#2976ca", "#1f5da1", "#16457a", "#0d2f55", "#05182f", "#87aef7", "#4794f5"],
                "presentationOptions": {"hasStackedSummaries": True},
                "reportBooleanFilter": "1 AND 2 AND 3 AND 4 AND 5",
                "reportFilters": [
                    {"column": "MT.NAME", "filterType": "fieldValue", "isRunPageEditable": True, "operator": "equals", "value": "timely engagement rate"},
                    {"column": "CM.COMPLETION_DATE", "filterType": "fieldValue", "isRunPageEditable": True, "operator": "equals", "value": ""},
                    {"column": "STATUS", "filterType": "fieldValue", "isRunPageEditable": True, "operator": "notEqual", "value": "Completed,Closed,Rejected,Cancelled"},
                    {"column": "OWNER", "filterType": "fieldValue", "isRunPageEditable": True, "operator": "equals", "value": "AP.DB.HES.DPD.ZH.BLND.NWR,AP.DB.HES.ZH.BLND.AVAMR,AP.DB.TSB.ENT.OM.ZH.BLND.VXR,AP.DB.HES.ZH.BLND.PUSH.VXR"},
                    {"column": "Case.Product_Family__c", "filterType": "fieldValue", "isRunPageEditable": True, "operator": "contains", "value": ""}
                ],
                "reportFormat": "TABULAR",
                "reportType": {"label": "Cases with Milestones", "type": "CaseMilestone"},
                "scope": "queue",
                "showGrandTotal": True,
                "showSubtotals": True,
                "sortBy": [{"sortColumn": "CM.TARGET_DATE", "sortOrder": "Asc"}],
                "standardDateFilter": {"column": "CREATED_DATEONLY", "durationValue": "CUSTOM", "endDate": None, "startDate": "2021-01-01"},
                "standardFilters": [{"name": "units", "value": "m"}],
                "supportsRoleHierarchy": False,
                "userOrHierarchyFilterId": None,
                "customSummaryFormula": {},
                "customDetailFormula": {},
                "buckets": [],
                "userOrHierarchyFilterName": None,
                "hierarchyScopeBindings": [],
                "dataCategoryFilters": [],
                "aggregateFilters": []
            }
        }

if __name__ == "__main__":
    # Test the agent
    with open("config.json", "r") as f:
        config = json.load(f)

    agent = DataCollectorAgent(config)
    raw_data = agent.collect()

    if raw_data:
        print("Raw data collected successfully")
        with open("test_raw_data.json", "w") as f:
            json.dump(raw_data, f, indent=2)
    else:
        print("Failed to collect data")
