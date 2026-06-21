import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.neighbors import KNeighborsClassifier
from sklearn.preprocessing import StandardScaler
from collections import Counter
from utils import get_file_extension_numeric
from datetime import datetime
import time

class MLEngine:
    """
    Handles machine learning operations:
    - K-Means for file clustering (Phase 3)
    - KNN for file importance classification (Phase 4)
    """
    def __init__(self, learning_system=None):
        self.learning_system = learning_system
        self.kmeans = KMeans(n_clusters=6, random_state=42)
        self.knn = KNeighborsClassifier(n_neighbors=5)
        self.scaler = StandardScaler()
        self.is_knn_trained = False
        self.cluster_labels = {} # Maps cluster ID to a string label
        
    def _extract_features(self, files_data):
        """
        Converts file metadata into numerical features for ML models.
        Features: ext_encoded, size, age_days, accessed_days_ago, name_length
        """
        features = []
        current_time = time.time()
        
        for f in files_data:
            if f.get('is_dir', False):
                continue
            ext_num = get_file_extension_numeric(f['extension'])
            size = f['size']
            age_days = (current_time - f['created_at']) / (24 * 3600)
            accessed_days_ago = (current_time - f['accessed_at']) / (24 * 3600)
            name_len = len(f['filename'])
            
            features.append([ext_num, size, max(0, age_days), max(0, accessed_days_ago), name_len])
            
        return np.array(features)

    def cluster_files(self, files_data):
        """
        Runs K-Means to cluster files and assigns labels.
        Returns the data with added 'cluster' and 'cluster_label' fields.
        """
        if not files_data:
            return files_data
            
        file_items = [f for f in files_data if not f.get('is_dir', False)]
        dir_items = [f for f in files_data if f.get('is_dir', False)]
        
        if not file_items:
            return files_data
            
        features = self._extract_features(file_items)
        scaled_features = self.scaler.fit_transform(features)
        
        # Fit and predict clusters
        clusters = self.kmeans.fit_predict(scaled_features)
        
        # Assign clusters to data
        for i, f in enumerate(file_items):
            f['cluster'] = int(clusters[i])
            
        # Dynamically determine cluster labels based on dominant extensions
        df = pd.DataFrame(file_items)
        self.cluster_labels = {}
        for c in range(6):
            cluster_files = df[df['cluster'] == c]
            if not cluster_files.empty:
                # Find most common extension in this cluster
                exts = cluster_files['extension'].tolist()
                most_common_ext = Counter(exts).most_common(1)[0][0]
                label = self._guess_label_from_extension(most_common_ext)
                self.cluster_labels[c] = label
            else:
                self.cluster_labels[c] = "Miscellaneous"
                
        # Assign labels
        for f in file_items:
            f['cluster_label'] = self.cluster_labels[f['cluster']]
            
        # Assign dummy labels to directories
        for d in dir_items:
            d['cluster'] = -1
            d['cluster_label'] = ""
            
        # Combine back (order doesn't matter much since it's just updating dicts in place,
        # but returning the original list is safest)
        return files_data

    def _guess_label_from_extension(self, ext):
        ext = ext.lower()
        if ext in ['.doc', '.docx', '.pdf', '.txt']: return "Documents"
        if ext in ['.jpg', '.png', '.mp4', '.mp3']: return "Media"
        if ext in ['.py', '.js', '.html', '.css', '.cpp']: return "Code"
        if ext in ['.zip', '.tar', '.gz', '.rar']: return "Archives"
        if ext in ['.tmp', '.log', '.bak']: return "Junk"
        return "Miscellaneous"

    def train_knn(self, initial_training_data=None):
        """
        Trains the KNN classifier. Uses decisions from learning system + initial base data.
        Labels: 0 (Important), 1 (Junk), 2 (Rarely Used), 3 (Archivable)
        """
        X = []
        y = []
        
        # Base/dummy training data to ensure it works out of the box
        # Format: [ext_encoded, size, age_days, accessed_days_ago, cluster]
        # Important
        X.append([1, 500000, 10, 1, 0]); y.append("Important")
        X.append([2, 1000000, 5, 2, 0]); y.append("Important")
        # Junk
        X.append([0, 1024, 300, 300, 1]); y.append("Junk")  # e.g., tmp file
        # Rarely Used
        X.append([1, 200000, 400, 350, 0]); y.append("Rarely Used")
        # Archivable
        X.append([4, 50000000, 500, 400, 0]); y.append("Archivable")
        
        # Append user decisions
        if self.learning_system:
            decisions = self.learning_system.get_training_data()
            for d in decisions:
                f = d['features']
                action = d['action']
                # Translate action to label
                label = "Important"
                if action == "deleted": label = "Junk"
                elif action == "archived": label = "Archivable"
                
                ext_num = get_file_extension_numeric(f.get('extension', ''))
                size = f.get('size', 0)
                age = f.get('age_days', 0)
                acc = f.get('accessed_days_ago', 0)
                cluster = f.get('cluster', 0)
                
                X.append([ext_num, size, age, acc, cluster])
                y.append(label)
                
        # Scale and train
        self.scaler_knn = StandardScaler()
        X_scaled = self.scaler_knn.fit_transform(X)
        self.knn.fit(X_scaled, y)
        self.is_knn_trained = True

    def predict_importance(self, file_data):
        """
        Predicts the importance of a single file and returns confidence.
        """
        if not self.is_knn_trained:
            self.train_knn()
            
        current_time = time.time()
        ext_num = get_file_extension_numeric(file_data['extension'])
        size = file_data['size']
        age_days = max(0, (current_time - file_data['created_at']) / (24 * 3600))
        accessed_days_ago = max(0, (current_time - file_data['accessed_at']) / (24 * 3600))
        cluster = file_data.get('cluster', 0)
        
        X = np.array([[ext_num, size, age_days, accessed_days_ago, cluster]])
        X_scaled = self.scaler_knn.transform(X)
        
        prediction = self.knn.predict(X_scaled)[0]
        probabilities = self.knn.predict_proba(X_scaled)[0]
        confidence = max(probabilities) * 100
        
        return prediction, confidence
