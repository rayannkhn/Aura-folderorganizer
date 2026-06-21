"""
Feature 1: Anomaly Detection
Uses Isolation Forest to flag files that are statistical outliers.
Also applies folder-context heuristic (e.g. .exe in Documents).
"""
import numpy as np
import time
from sklearn.ensemble import IsolationForest
from utils import get_file_extension_numeric

# Expected extensions per common folder name
FOLDER_EXPECTATIONS = {
    'documents': ['.pdf', '.doc', '.docx', '.txt', '.rtf', '.odt', '.csv', '.xlsx', '.pptx'],
    'pictures':  ['.jpg', '.jpeg', '.png', '.gif', '.bmp', '.svg', '.webp'],
    'images':    ['.jpg', '.jpeg', '.png', '.gif', '.bmp', '.svg', '.webp'],
    'photos':    ['.jpg', '.jpeg', '.png', '.gif', '.bmp', '.svg', '.webp'],
    'videos':    ['.mp4', '.avi', '.mkv', '.mov', '.wmv', '.flv'],
    'music':     ['.mp3', '.wav', '.flac', '.aac', '.ogg'],
    'downloads': [],  # anything goes in downloads
    'desktop':   [],
    'code':      ['.py', '.js', '.html', '.css', '.cpp', '.c', '.java', '.go', '.rs'],
}


class AnomalyDetector:
    def __init__(self):
        self.model = IsolationForest(contamination=0.1, random_state=42)

    def detect(self, files_data):
        """
        Returns a list of dicts: {file, reason, score}
        for every file flagged as anomalous.
        """
        file_items = [f for f in files_data if not f.get('is_dir', False)]
        if len(file_items) < 5:
            return []

        features = self._build_features(file_items)
        predictions = self.model.fit_predict(features)
        scores = self.model.decision_function(features)

        anomalies = []
        for i, pred in enumerate(predictions):
            f = file_items[i]
            if pred == -1:
                reason = self._explain(f)
                anomalies.append({
                    'file': f,
                    'reason': reason,
                    'score': float(scores[i])
                })
        return anomalies

    def _build_features(self, file_items):
        current_time = time.time()
        rows = []
        for f in file_items:
            ext_num = get_file_extension_numeric(f.get('extension', ''))
            size = f.get('size', 0)
            age = max(0, (current_time - f.get('created_at', current_time)) / 86400)
            acc = max(0, (current_time - f.get('accessed_at', current_time)) / 86400)
            name_len = len(f.get('filename', ''))
            rows.append([ext_num, size, age, acc, name_len])
        return np.array(rows)

    def _explain(self, f):
        """Generate a human-readable reason for the anomaly."""
        from pathlib import Path
        ext = f.get('extension', '').lower()
        parent = Path(f['path']).parent.name.lower()

        # Check folder-context mismatch
        if parent in FOLDER_EXPECTATIONS and FOLDER_EXPECTATIONS[parent]:
            expected = FOLDER_EXPECTATIONS[parent]
            if ext and ext not in expected:
                return f"Unusual file type ({ext}) for '{parent}/' folder"

        return "This file doesn't belong here — unusual file type for this location"
