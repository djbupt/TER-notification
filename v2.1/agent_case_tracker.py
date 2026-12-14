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
                return set(data.get('known_case_numbers', []))
        return set()

    def _save_known_cases(self):
        """Save known cases to file"""
        with open(self.known_cases_file, 'w') as f:
            json.dump({
                'known_case_numbers': list(self.known_cases),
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
        new_case_numbers = current_case_numbers - self.known_cases
        new_cases = [case for case in current_cases if case['case_number'] in new_case_numbers]

        # Update known cases
        self.known_cases.update(current_case_numbers)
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
