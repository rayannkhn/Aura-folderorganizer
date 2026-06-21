"""
Feature 6: Scheduled Auto Scan
Background QThread that checks schedule.json every 60 s and triggers scans when due.
Uses plyer for cross-platform desktop notifications.
"""
import json
import time
from pathlib import Path
from datetime import datetime, timedelta
from PyQt5.QtCore import QThread, pyqtSignal
from utils import APP_DATA_DIR

SCHEDULE_FILE = APP_DATA_DIR / "schedule.json"


def load_schedule():
    if SCHEDULE_FILE.exists():
        try:
            with open(SCHEDULE_FILE, 'r') as f:
                return json.load(f)
        except (json.JSONDecodeError, IOError):
            return {}
    return {}


def save_schedule(data):
    APP_DATA_DIR.mkdir(parents=True, exist_ok=True)
    with open(SCHEDULE_FILE, 'w') as f:
        json.dump(data, f, indent=2)


class SchedulerThread(QThread):
    scan_due = pyqtSignal(str)   # emits folder path when a scan is due

    def __init__(self):
        super().__init__()
        self._running = True
        self.setDaemon(True)

    def setDaemon(self, val):
        self.setTerminationEnabled(True)

    def run(self):
        while self._running:
            try:
                schedule = load_schedule()
                if schedule.get('enabled') and schedule.get('folder'):
                    next_time = schedule.get('next_scan')
                    if next_time:
                        next_dt = datetime.fromisoformat(next_time)
                        if datetime.now() >= next_dt:
                            self.scan_due.emit(schedule['folder'])
                            freq = schedule.get('frequency', 'daily')
                            delta = {'daily': timedelta(days=1),
                                     'weekly': timedelta(weeks=1),
                                     'monthly': timedelta(days=30)}.get(freq, timedelta(days=1))
                            schedule['next_scan'] = (datetime.now() + delta).isoformat()
                            schedule['last_scan'] = datetime.now().isoformat()
                            save_schedule(schedule)
            except Exception:
                pass
            # sleep in 1s increments so stop() is responsive
            for _ in range(60):
                if not self._running:
                    break
                time.sleep(1)

    def stop(self):
        self._running = False


def send_notification(title, message):
    """Send a cross-platform desktop notification using plyer."""
    try:
        from plyer import notification
        notification.notify(title=title, message=message, timeout=10)
    except Exception:
        pass   # fail silently if notifications not available
