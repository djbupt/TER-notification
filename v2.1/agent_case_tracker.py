"""
Case Tracker Agent
Maintains known case list and detects new cases
"""

import json
from datetime import datetime
import os

class CaseTrackerAgent:
    def __init__(self, config):
        self.config = config
        self.known_cases_file = config['paths']['known_cases']
        self.known_cases = self._load_known_cases()

    def _load_known_cases(self):
        """Load known cases from file"""
        if os.path.exists(self.known_cases_file):
            with open(self.known_cases_file, 'r') as f:
                data = json.load(f)
                # Check if using new format (with 'known_cases' array)
                if 'known_cases' in data:
                    # New format: list of {case_number, first_detected}
                    return {item['case_number']: item['first_detected'] for item in data['known_cases']}
                else:
                    # Old format: simple array of case numbers
                    # Migrate to new format with current timestamp
                    old_numbers = data.get('known_case_numbers', [])
                    return {num: datetime.now().isoformat() for num in old_numbers}
        return {}

    def _save_known_cases(self):
        """Save known cases to file"""
        # Convert dict to list format
        known_cases_list = [
            {'case_number': case_num, 'first_detected': first_time}
            for case_num, first_time in self.known_cases.items()
        ]
        
        with open(self.known_cases_file, 'w') as f:
            json.dump({
                'known_cases': known_cases_list,
                'last_updated': datetime.now().isoformat()
            }, f, indent=2)

    def track(self, current_cases):
        """
        Track cases and detect new ones
        Returns: List of new cases
        """
        print(f"[{datetime.now().isoformat()}] Case Tracker: Tracking {len(current_cases)} cases...")

        current_case_numbers = {case['case_number'] for case in current_cases}

        # Find new cases
        new_case_numbers = current_case_numbers - set(self.known_cases.keys())
        new_cases = [case for case in current_cases if case['case_number'] in new_case_numbers]

        # Update known cases with first detected time for new cases
        now = datetime.now().isoformat()
        for case_num in current_case_numbers:
            if case_num not in self.known_cases:
                self.known_cases[case_num] = now

        self._save_known_cases()

        print(f"[{datetime.now().isoformat()}] Case Tracker: Found {len(new_cases)} new cases")

        if new_cases:
            print(f"[{datetime.now().isoformat()}] Case Tracker: New case numbers: {new_case_numbers}")

        return new_cases

if __name__ == "__main__":
    # Test the agent
    with open("config.json", "r") as f:
        config = json.load(f)

    agent = CaseTrackerAgent(config)

    # Test with some cases
    test_cases = [
        {"case_number": "235259229", "subject": "test"},
        {"case_number": "235260952", "subject": "new case"}
    ]

    new_cases = agent.track(test_cases)
    print(f"New cases: {len(new_cases)}")
    for case in new_cases:
        print(f"  - {case['case_number']}: {case['subject']}")

    # Show known cases with timestamps
    print(f"\nKnown cases with first detected times:")
    for case_num, first_time in agent.known_cases.items():
        print(f"  - {case_num}: {first_time}")
