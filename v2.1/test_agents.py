"""
Test script for all agents
"""

import json
import sys
import io

# Set UTF-8 encoding for stdout
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

from agent_data_collector import DataCollectorAgent
from agent_data_processor import DataProcessorAgent
from agent_case_tracker import CaseTrackerAgent
from agent_notification import NotificationAgent

def test_data_collector():
    print("\n=== Testing Data Collector Agent ===")
    with open("config.json", "r") as f:
        config = json.load(f)

    agent = DataCollectorAgent(config)
    raw_data = agent.collect()

    if raw_data:
        print("✓ Data Collector: SUCCESS")
        with open("test_raw_data.json", "w") as f:
            json.dump(raw_data, f, indent=2)
        return raw_data
    else:
        print("✗ Data Collector: FAILED")
        return None

def test_data_processor(raw_data):
    print("\n=== Testing Data Processor Agent ===")
    with open("config.json", "r") as f:
        config = json.load(f)

    agent = DataProcessorAgent(config)
    processed_cases = agent.process(raw_data)

    if processed_cases:
        print(f"✓ Data Processor: SUCCESS ({len(processed_cases)} cases)")
        return processed_cases
    else:
        print("✗ Data Processor: FAILED")
        return []

def test_case_tracker(processed_cases):
    print("\n=== Testing Case Tracker Agent ===")
    with open("config.json", "r") as f:
        config = json.load(f)

    agent = CaseTrackerAgent(config)
    new_cases = agent.track(processed_cases)

    print(f"✓ Case Tracker: SUCCESS ({len(new_cases)} new cases)")
    return new_cases

def test_notification(new_cases):
    print("\n=== Testing Notification Agent ===")
    with open("config.json", "r") as f:
        config = json.load(f)

    agent = NotificationAgent(config)
    success = agent.notify(new_cases)

    if success:
        print("✓ Notification Agent: SUCCESS")
    else:
        print("✗ Notification Agent: FAILED")

    return success

if __name__ == "__main__":
    print("=== Testing All Agents ===")

    # Test 1: Data Collector
    raw_data = test_data_collector()

    if not raw_data:
        print("\nCannot proceed without raw data. Exiting.")
        exit(1)

    # Test 2: Data Processor
    processed_cases = test_data_processor(raw_data)

    if not processed_cases:
        print("\nNo processed cases. Exiting.")
        exit(1)

    # Test 3: Case Tracker
    new_cases = test_case_tracker(processed_cases)

    # Test 4: Notification (only if there are new cases)
    if new_cases:
        test_notification(new_cases)
    else:
        print("\n=== Skipping Notification Test (no new cases) ===")

    print("\n=== All Tests Completed ===")
