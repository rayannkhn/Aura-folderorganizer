"""
Feature 3: Predict Future Junk
Uses Linear Regression to estimate how likely each file is to become junk
within the next 30 days, based on access patterns and age.
"""
import numpy as np
import time
from sklearn.linear_model import LinearRegression
from utils import get_file_extension_numeric


class JunkPredictor:
    def __init__(self):
        self.model = LinearRegression()
        self._train_base_model()

    def _train_base_model(self):
        """Train on synthetic data representing the junk lifecycle."""
        # Features: [age_days, days_since_access, days_since_modification, size_kb, ext_encoded]
        # Label:    junk_score 0.0 - 1.0
        X = np.array([
            [5,    1,   2,   500,   1],   # new, recently used doc → low junk
            [10,   3,   5,   2000,  2],   # recent media → low
            [30,   25,  28,  100,   0],   # month old, untouched → medium
            [90,   80,  85,  50,    0],   # 3 months, never touched → high
            [200,  190, 195, 10,    0],   # old tiny unknown → very high
            [365,  360, 360, 5,     0],   # year old, abandoned → max
            [15,   1,   1,   50000, 3],   # recent code → low
            [60,   55,  58,  200,   0],   # 2 months untouched → high
            [7,    2,   3,   100000,4],   # recent archive → low
            [180,  170, 175, 300,   0],   # 6 months dead → very high
        ])
        y = np.array([0.05, 0.08, 0.35, 0.72, 0.88, 0.95, 0.06, 0.65, 0.10, 0.85])
        self.model.fit(X, y)

    def predict(self, files_data):
        """
        Returns list of {file, junk_score} sorted by score descending.
        junk_score is clamped to 0-100%.
        """
        current_time = time.time()
        file_items = [f for f in files_data if not f.get('is_dir', False)]
        if not file_items:
            return []

        features = []
        for f in file_items:
            age = max(0, (current_time - f.get('created_at', current_time)) / 86400)
            acc = max(0, (current_time - f.get('accessed_at', current_time)) / 86400)
            mod = max(0, (current_time - f.get('modified_at', current_time)) / 86400)
            size_kb = f.get('size', 0) / 1024
            ext = get_file_extension_numeric(f.get('extension', ''))
            features.append([age, acc, mod, size_kb, ext])

        X = np.array(features)
        raw_scores = self.model.predict(X)

        results = []
        for i, f in enumerate(file_items):
            score = float(np.clip(raw_scores[i] * 100, 0, 100))
            results.append({'file': f, 'junk_score': score})

        results.sort(key=lambda x: x['junk_score'], reverse=True)
        return results
