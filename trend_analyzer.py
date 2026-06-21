"""
Feature 7: Storage Trend Report
Saves a snapshot of storage stats after every scan to history.json.
Provides trend data for line graphs and summary cards.
"""
import json
from pathlib import Path
from datetime import datetime
from collections import Counter
from utils import APP_DATA_DIR

HISTORY_FILE = APP_DATA_DIR / "history.json"


class TrendAnalyzer:
    def __init__(self):
        self.history = self._load()

    def _load(self):
        if HISTORY_FILE.exists():
            try:
                with open(HISTORY_FILE, 'r') as f:
                    return json.load(f)
            except (json.JSONDecodeError, IOError):
                return []
        return []

    def _save(self):
        with open(HISTORY_FILE, 'w') as f:
            json.dump(self.history, f, indent=2)

    def record_snapshot(self, files_data, duplicates):
        """Record a snapshot of current storage stats."""
        file_items = [f for f in files_data if not f.get('is_dir', False)]
        total_size = sum(f.get('size', 0) for f in file_items)
        total_files = len(file_items)

        # Junk size — files classified as Junk
        junk_size = sum(f.get('size', 0) for f in file_items if f.get('importance') == 'Junk')

        # Duplicate size — total size of all duplicate copies (excluding the kept one)
        dup_size = 0
        for group in duplicates:
            files = group.get('files', [])
            if len(files) > 1:
                dup_size += sum(f.get('size', 0) for f in files[1:])

        # Files by category
        cats = Counter(f.get('cluster_label', 'Unknown') for f in file_items)

        snapshot = {
            'timestamp': datetime.now().isoformat(),
            'total_files': total_files,
            'total_size': total_size,
            'junk_size': junk_size,
            'duplicate_size': dup_size,
            'files_by_category': dict(cats),
        }
        self.history.append(snapshot)
        self._save()

    def get_trend_data(self):
        """Returns lists for plotting: timestamps, total_sizes, junk_sizes, dup_sizes."""
        timestamps = [h['timestamp'][:10] for h in self.history]  # date only
        totals = [h['total_size'] / (1024*1024) for h in self.history]
        junks = [h['junk_size'] / (1024*1024) for h in self.history]
        dups = [h['duplicate_size'] / (1024*1024) for h in self.history]
        return timestamps, totals, junks, dups

    def get_summary(self):
        """Returns summary strings comparing latest scan to previous."""
        if len(self.history) < 2:
            return None
        prev = self.history[-2]
        curr = self.history[-1]
        junk_delta = (curr['junk_size'] - prev['junk_size']) / (1024*1024)
        total_freed = sum(
            max(0, self.history[i]['total_size'] - self.history[i+1]['total_size'])
            for i in range(len(self.history)-1)
        ) / (1024*1024)
        return {
            'junk_delta_mb': round(junk_delta, 2),
            'total_freed_mb': round(total_freed, 2),
        }
