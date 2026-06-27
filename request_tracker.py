import time
from datetime import datetime


class RequestTracker:
    """Tracks per-session limits: stop when too many date-request failures or max time reached."""

    def __init__(self, max_retries, max_time):
        self.failures = 0
        self.max_retries = max_retries
        self.max_time = max_time
        self.start_time = time.time()

    def record_failure(self):
        """Call when a date request failed (e.g. connection error). Only failures count toward max_retries."""
        self.failures += 1
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        print(f"[{timestamp}] Date request failure {self.failures} of {self.max_retries}")

    def should_retry(self):
        if self.failures > self.max_retries:
            print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] Max retries reached ({self.failures} failures)")
            return False
        elapsed_time = time.time() - self.start_time
        if elapsed_time > self.max_time:
            print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] Max time reached ({int(elapsed_time)}s)")
            return False
        return True
