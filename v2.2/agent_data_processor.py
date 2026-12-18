"""
Data Processor Agent
Filters China-related cases and processes data
"""

import json
from datetime import datetime, timezone, timedelta

class DataProcessorAgent:
    def __init__(self, config):
        self.config = config
        self.china_queues = config['china_queues']
        self.china_countries = config['china_countries']
        self.filter_keywords = config['filter_keywords']

    def process(self, raw_data):
        """
        Process raw data and filter China-related cases
        Returns: List of processed cases
        """
        print(f"[{datetime.now().isoformat()}] Data Processor: Starting data processing...")

        if not raw_data:
            print(f"[{datetime.now().isoformat()}] Data Processor: No raw data to process")
            return []

        try:
            # Extract data from raw response
            actions = raw_data.get('actions', [])
            if not actions:
                print(f"[{datetime.now().isoformat()}] Data Processor: No actions in response")
                return []

            action_data = actions[0].get('returnValue', {})
            fact_map = action_data.get('factMap', {})
            
            # Debug: print factMap structure
            print(f"[DEBUG] factMap keys count: {len(fact_map)}")
            print(f"[DEBUG] Sample factMap keys: {list(fact_map.keys())[:5]}")

            # Parse cases from factMap
            all_cases = self._parse_fact_map(fact_map)
            print(f"[DEBUG] Total cases parsed: {len(all_cases)}")

            # Filter China-related cases
            china_cases = self._filter_china_cases(all_cases)

            print(f"[{datetime.now().isoformat()}] Data Processor: Found {len(china_cases)} China-related cases")
            return china_cases

        except Exception as e:
            print(f"[{datetime.now().isoformat()}] Data Processor: Error - {e}")
            return []

    def _parse_fact_map(self, fact_map):
        """Parse cases from factMap - dataCells format"""
        cases = []

        for key, value in fact_map.items():
            if 'T!T' in key:  # This is the data rows
                rows = value.get('rows', [])
                for row in rows:
                    data_cells = row.get('dataCells', [])
                    if len(data_cells) >= 10:  # Ensure we have enough columns
                        case = {
                            "case_number": data_cells[0].get('label'),
                            "product_name": data_cells[1].get('label'),
                            "status": data_cells[2].get('label'),
                            "priority": data_cells[3].get('label'),
                            "origin": data_cells[4].get('label'),
                            "subject": data_cells[5].get('label'),
                            "created_date": data_cells[6].get('value'),
                            "milestone_name": data_cells[7].get('label'),
                            "ter_target_time": self._convert_to_gmt8(data_cells[8].get('value')),
                            "completion_date": data_cells[9].get('value'),
                            "is_violated": data_cells[10].get('value'),
                            "dse_enabled": data_cells[11].get('value'),
                            "owner": data_cells[12].get('label'),
                            "country_code": data_cells[13].get('label') if len(data_cells) > 13 else "",
                            "support_country": data_cells[14].get('label') if len(data_cells) > 14 else ""
                        }
                        cases.append(case)

        return cases

    def _filter_china_cases(self, all_cases):
        """Filter China-related cases"""
        china_cases = []

        for case in all_cases:
            filter_reasons = []

            # Check queue
            if case['owner'] in self.china_queues:
                filter_reasons.append("China queue")

            # Check country
            country = case['country_code'] or case['support_country']
            if any(cn in str(country).upper() for cn in self.china_countries):
                filter_reasons.append(f"China country: {country}")

            # Check keywords in subject
            subject = case['subject'] or ""
            if any(kw in subject.upper() for kw in self.filter_keywords):
                filter_reasons.append("China keyword in title")

            # If any filter reason matches, include the case
            if filter_reasons:
                case['filter_reason'] = filter_reasons
                china_cases.append(case)

        return china_cases

    def _convert_to_gmt8(self, utc_datetime_str):
        """Convert UTC datetime string to GMT+8 (China Standard Time)"""
        if not utc_datetime_str:
            return utc_datetime_str
        
        try:
            # Parse UTC datetime
            utc_dt = datetime.fromisoformat(utc_datetime_str.replace('Z', '+00:00'))
            
            # Convert to GMT+8 (UTC+8)
            gmt8_tz = timezone(timedelta(hours=8))
            gmt8_dt = utc_dt.astimezone(gmt8_tz)
            
            # Format as string
            return gmt8_dt.strftime('%Y-%m-%d %H:%M:%S')
        except Exception as e:
            print(f"[DEBUG] Error converting time: {e}")
            return utc_datetime_str

if __name__ == "__main__":
    # Test the agent
    with open("config.json", "r") as f:
        config = json.load(f)

    # Load test data
    try:
        with open("test_raw_data.json", "r") as f:
            raw_data = json.load(f)
    except FileNotFoundError:
        print("No test data found. Run data collector first.")
        raw_data = None

    agent = DataProcessorAgent(config)
    processed_cases = agent.process(raw_data)

    print(f"\nProcessed {len(processed_cases)} China-related cases:")
    for case in processed_cases:
        print(f"  - {case['case_number']}: {case['subject'][:50]}")
