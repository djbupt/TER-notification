"""
Orchestrator Agent
Coordinates all agents and manages the monitoring loop
"""

import json
import time
from datetime import datetime
import os
import sys
import logging
from logging.handlers import TimedRotatingFileHandler

# Import agents
from agent_data_collector import DataCollectorAgent
from agent_data_processor import DataProcessorAgent
from agent_case_tracker import CaseTrackerAgent
from agent_notification import NotificationAgent


def setup_logging(log_file):
    """Setup logging with TimedRotatingFileHandler"""
    # Ensure log directory exists
    log_dir = os.path.dirname(log_file)
    if log_dir:
        os.makedirs(log_dir, exist_ok=True)

    # Configure root logger
    logger = logging.getLogger()
    logger.setLevel(logging.INFO)

    # Clear existing handlers
    logger.handlers.clear()

    # TimedRotatingFileHandler: rotate daily, keep 7 days
    file_handler = TimedRotatingFileHandler(
        log_file,
        when='midnight',
        interval=1,
        backupCount=7,
        encoding='utf-8'
    )
    file_handler.suffix = "%Y-%m-%d"
    file_handler.setLevel(logging.INFO)
    file_formatter = logging.Formatter('[%(asctime)s] %(message)s', datefmt='%Y-%m-%dT%H:%M:%S')
    file_handler.setFormatter(file_formatter)
    logger.addHandler(file_handler)

    return logger


class OrchestratorAgent:
    def __init__(self, config_path="config.json"):
        self.config = self._load_config(config_path)
        self.log_file = self.config['orchestrator']['log_file']
        self.interval_minutes = self.config['orchestrator']['interval_minutes']

        # Setup logging
        self.logger = setup_logging(self.log_file)

        # Initialize agents
        self.data_collector = DataCollectorAgent(self.config)
        self.data_processor = DataProcessorAgent(self.config)
        self.case_tracker = CaseTrackerAgent(self.config)
        self.notification_agent = NotificationAgent(self.config)

    def _load_config(self, config_path):
        """Load configuration"""
        with open(config_path, 'r') as f:
            return json.load(f)

    def _log(self, message):
        """Log message"""
        self.logger.info(message)

    def run_cycle(self):
        """Run one monitoring cycle"""
        cycle_start = datetime.now()
        self._log(f"=== Starting monitoring cycle ===")

        # Step 1: Collect data
        self._log("Step 1: Collecting data from Salesforce API...")
        raw_data = self.data_collector.collect()

        if not raw_data:
            self._log("ERROR: Failed to collect data. Skipping this cycle.")
            return False

        # Step 2: Process data
        self._log("Step 2: Processing data...")
        processed_cases = self.data_processor.process(raw_data)

        if not processed_cases:
            self._log("No China-related cases found.")
            return True

        self._log(f"Found {len(processed_cases)} China-related cases")

        # Save all cases to output file
        output_file = self.config['paths']['output_data']
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump({
                'timestamp': datetime.now().isoformat(),
                'total_cases': len(processed_cases),
                'cases': processed_cases
            }, f, indent=2, ensure_ascii=False)
        self._log(f"Saved cases to {output_file}")

        # Step 3: Track cases and detect new ones
        self._log("Step 3: Tracking cases and detecting new ones...")
        new_cases = self.case_tracker.track(processed_cases)

        if not new_cases:
            self._log("No new cases detected.")
            return True

        self._log(f"Detected {len(new_cases)} new cases")

        # Step 4: Send notification
        self._log("Step 4: Sending notification...")
        notification_success = self.notification_agent.notify(new_cases)

        if notification_success:
            self._log("Notification sent successfully")
        else:
            self._log("ERROR: Failed to send notification")

        cycle_end = datetime.now()
        cycle_duration = (cycle_end - cycle_start).total_seconds()
        self._log(f"=== Cycle completed in {cycle_duration:.2f} seconds ===")

        return notification_success

    def run(self):
        """Run the monitoring loop"""
        self._log("=== Salesforce Monitor Orchestrator Started ===")
        self._log(f"Interval: {self.interval_minutes} minutes")
        self._log(f"Report ID: {self.config['salesforce']['report_id']}")
        self._log(f"China queues: {self.config['china_queues']}")
        self._log("\nPress Ctrl+C to stop\n")

        cycle_count = 0

        try:
            while True:
                cycle_count += 1
                self._log(f"\n--- Cycle {cycle_count} ---")

                try:
                    self.run_cycle()
                except Exception as e:
                    self._log(f"ERROR in cycle {cycle_count}: {e}")
                    import traceback
                    self._log(traceback.format_exc())

                # Wait for next cycle
                self._log(f"Waiting {self.interval_minutes} minutes until next cycle...")
                time.sleep(self.interval_minutes * 60)

        except KeyboardInterrupt:
            self._log("\n=== Orchestrator stopped by user ===")
        except Exception as e:
            self._log(f"\n=== Orchestrator stopped due to error: {e} ===")

if __name__ == "__main__":
    # Setup logging first
    config = json.load(open("config.json"))
    log_file = config['orchestrator']['log_file']
    setup_logging(log_file)

    orchestrator = OrchestratorAgent()
    orchestrator.run()
