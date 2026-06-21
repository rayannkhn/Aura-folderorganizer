import sys
import os
import shutil
import copy
from pathlib import Path
from PyQt5.QtWidgets import QApplication
from utils import setup_app_data_dir, load_exclusions, save_exclusions
from scanner import FileSystemScanner
from learning import LearningSystem
from ml_engine import MLEngine
from search_algorithms import SearchAlgorithms
from anomaly_detection import AnomalyDetector
from junk_predictor import JunkPredictor
from relationship_graph import RelationshipGraph
from smart_rename import SmartRenamer
from trend_analyzer import TrendAnalyzer
from nlp_parser import NLPParser
from scheduler import SchedulerThread, send_notification
from security_scanner import SecurityScanner
from archive_suggester import ArchiveSuggester
from backup_suggester import BackupSuggester
from report_generator import ReportGenerator
from content_search import ContentSearcher
from heatmap import ActivityHeatmap
from gui import AIOrganizerGUI


class AIOrganizerBackend:
    """Main controller class that ties all modules together."""

    def __init__(self):
        setup_app_data_dir()
        self.current_folder = None
        self.scanner = FileSystemScanner()
        self.learning_system = LearningSystem()
        self.ml_engine = MLEngine(learning_system=self.learning_system)
        self.search_algo = SearchAlgorithms(ml_engine=self.ml_engine)

        # New feature modules
        self.anomaly_detector = AnomalyDetector()
        self.junk_predictor = JunkPredictor()
        self.relationship_graph = RelationshipGraph()
        self.smart_renamer = SmartRenamer()
        self.trend_analyzer = TrendAnalyzer()
        self.nlp_parser = NLPParser()
        self.security_scanner = SecurityScanner()
        self.archive_suggester = ArchiveSuggester()
        self.backup_suggester = BackupSuggester()
        self.report_generator = ReportGenerator()
        self.content_searcher = ContentSearcher()
        self.heatmap_gen = ActivityHeatmap()

        # Data stores
        self.junk_suggestions = []
        self.folder_suggestions = []
        self.anomalies = []
        self.future_junk = []
        self.rename_suggestions = []
        self.pending_actions = {}
        self.action_stack = []
        self.before_snapshot = []  # For before/after view
        self.security_risks = []
        self.archive_suggestions = []
        self.backup_data = {}
        self.search_results = []
        self.heatmap_activity = {}

        # Scheduler
        self.scheduler = SchedulerThread()
        self.scheduler.scan_due.connect(self._on_scheduled_scan)
        self.scheduler.start()

    def _on_scheduled_scan(self, folder):
        """Called by scheduler thread when a scan is due."""
        self.current_folder = folder
        self.scanner.scan_directory(folder)
        self.scanner.detect_duplicates()
        self.process_scanned_data()
        jc = len(self.junk_suggestions)
        dc = len(self.scanner.duplicates)
        send_notification(
            "AI Organizer",
            f"Found {jc} junk files and {dc} duplicates — click to review"
        )

    # --- Exclusion management ---
    def add_exclusion(self, path):
        exclusions = load_exclusions()
        if path not in exclusions:
            exclusions.append(path)
            save_exclusions(exclusions)

    def remove_exclusion(self, path):
        exclusions = load_exclusions()
        if path in exclusions:
            exclusions.remove(path)
            save_exclusions(exclusions)

    def get_exclusions(self):
        return load_exclusions()

    # --- Core processing pipeline ---
    def process_scanned_data(self):
        """Runs ALL ML and algorithms on scanned data."""
        if not self.scanner.files_data:
            return

        # Save before-snapshot for before/after view (only if empty)
        if not self.before_snapshot:
            self.before_snapshot = copy.deepcopy(self.scanner.files_data)

        # Phase 3: Cluster files (K-Means)
        self.scanner.files_data = self.ml_engine.cluster_files(self.scanner.files_data)

        # Phase 4: Classify Importance (KNN)
        if not self.ml_engine.is_knn_trained:
            self.ml_engine.train_knn()
        for f in self.scanner.files_data:
            if f.get('is_dir', False):
                continue
            pred, conf = self.ml_engine.predict_importance(f)
            f['importance'] = pred
            f['confidence'] = conf

        # Phase 5: Junk Detection (Hill Climbing)
        self.junk_suggestions = self.search_algo.hill_climbing_junk_detection(self.scanner.files_data)

        # Phase 6: Smart Folder Structure (A*)
        self.folder_suggestions = self.search_algo.a_star_folder_structure(
            self.scanner.files_data, self.current_folder)

        # Feature 1: Anomaly Detection (Isolation Forest)
        self.anomalies = self.anomaly_detector.detect(self.scanner.files_data)

        # Feature 3: Future Junk Prediction (Linear Regression)
        self.future_junk = self.junk_predictor.predict(self.scanner.files_data)

        # Feature 2: Relationship Graph (BFS)
        self.relationship_graph.build(
            self.scanner.files_data, self.scanner.duplicates)

        # Feature 8: Smart Rename
        self.rename_suggestions = self.smart_renamer.detect_bad_names(self.scanner.files_data)

        # Feature 7: Storage Trend snapshot
        self.trend_analyzer.record_snapshot(
            self.scanner.files_data, self.scanner.duplicates)

        # Feature 1 (New): Security Scan
        self.security_risks = self.security_scanner.scan_all(self.scanner.files_data)

        # Feature 2 (New): Archive Suggester
        self.archive_suggestions = self.archive_suggester.suggest_archives(self.scanner.files_data)

        # Feature 3 (New): Backup Suggester
        self.backup_data = self.backup_suggester.analyze_backup_needs(self.scanner.files_data)

        # Feature 6 (New): Heatmap Data
        self.heatmap_activity = self.heatmap_gen.generate_data(self.scanner.files_data)

    # --- Suggestion handling ---
    def mark_suggestion(self, suggestion, action):
        file_path = suggestion['file']['path']
        self.pending_actions[file_path] = {"suggestion": suggestion, "action": action}
        log_action = "deleted" if action == "accept" else "kept"
        self.learning_system.log_decision(suggestion['file'], log_action)

    def execute_actions(self):
        recovery_dir = os.path.join(self.current_folder, "AI_Recovery")
        os.makedirs(recovery_dir, exist_ok=True)
        actions_taken = []
        for file_path, data in self.pending_actions.items():
            if data['action'] == 'accept':
                try:
                    filename = Path(file_path).name
                    dest = os.path.join(recovery_dir, filename)
                    counter = 1
                    while os.path.exists(dest):
                        name, ext = os.path.splitext(filename)
                        dest = os.path.join(recovery_dir, f"{name}_{counter}{ext}")
                        counter += 1
                    shutil.move(file_path, dest)
                    actions_taken.append({"source": file_path, "dest": dest})
                except Exception as e:
                    print(f"Error moving {file_path}: {e}")
        if actions_taken:
            self.action_stack.append(actions_taken)
        self.pending_actions.clear()

    def move_to_recovery(self, file_paths):
        recovery_dir = os.path.join(self.current_folder, "AI_Recovery")
        os.makedirs(recovery_dir, exist_ok=True)
        actions_taken = []
        for path in file_paths:
            try:
                filename = Path(path).name
                dest = os.path.join(recovery_dir, filename)
                counter = 1
                while os.path.exists(dest):
                    name, ext = os.path.splitext(filename)
                    dest = os.path.join(recovery_dir, f"{name}_{counter}{ext}")
                    counter += 1
                shutil.move(path, dest)
                actions_taken.append({"source": path, "dest": dest})
            except Exception as e:
                print(f"Error moving {path}: {e}")
        if actions_taken:
            self.action_stack.append(actions_taken)

    def undo_last_action(self):
        if not self.action_stack:
            return
        for action in self.action_stack.pop():
            try:
                source_dir = os.path.dirname(action['source'])
                os.makedirs(source_dir, exist_ok=True)
                shutil.move(action['dest'], action['source'])
            except Exception as e:
                print(f"Undo error: {e}")

    def execute_folder_restructure(self, selected_moves):
        actions_taken = []
        for move in selected_moves:
            source, target = move['source'], move['target']
            try:
                target_dir = os.path.dirname(target)
                os.makedirs(target_dir, exist_ok=True)
                if os.path.exists(target):
                    fn = Path(target).name
                    name, ext = os.path.splitext(fn)
                    c = 1
                    while os.path.exists(os.path.join(target_dir, f"{name}_{c}{ext}")):
                        c += 1
                    target = os.path.join(target_dir, f"{name}_{c}{ext}")
                shutil.move(source, target)
                actions_taken.append({"source": source, "dest": target})
            except Exception as e:
                print(f"Error moving {source}: {e}")
        if actions_taken:
            self.action_stack.append(actions_taken)
            self.scanner.scan_directory(self.current_folder)
            self.process_scanned_data()

    def execute_renames(self, renames):
        """Execute accepted rename suggestions. renames = [{file, new_name}]"""
        actions_taken = []
        for r in renames:
            old_path = r['file']['path']
            new_name = r['new_name']
            new_path = str(Path(old_path).parent / new_name)
            try:
                if not os.path.exists(new_path):
                    os.rename(old_path, new_path)
                    actions_taken.append({"source": old_path, "dest": new_path})
                    self.learning_system.log_decision(r['file'], "renamed")
            except Exception as e:
                print(f"Rename error: {e}")
        if actions_taken:
            self.action_stack.append(actions_taken)

    def nlp_query(self, query):
        if "containing" in query.lower() or "search" in query.lower():
            # Trigger content search if keyword matches
            q = query.replace("find files containing", "").replace("search inside", "").strip()
            self.search_results = self.content_searcher.search_all(self.scanner.files_data, q)
            return self.search_results
        return self.nlp_parser.parse(query, self.scanner.files_data)

    def execute_archive(self, suggestion):
        """Feature 2: Creates a zip archive and moves originals to recovery."""
        import zipfile
        category = suggestion['category']
        year = suggestion['year']
        zip_name = f"archive_{category}_{year}.zip"
        zip_path = os.path.join(self.current_folder, zip_name)
        
        try:
            with zipfile.ZipFile(zip_path, 'w') as zipf:
                for f in suggestion['files']:
                    zipf.write(f['path'], os.path.basename(f['path']))
            
            # Move originals to recovery
            self.move_to_recovery([f['path'] for f in suggestion['files']])
            return zip_path
        except Exception as e:
            print(f"Archive error: {e}")
            return None

    def generate_full_report(self):
        """Feature 4: Generates the PDF report."""
        stats = {
            'folder_path': self.current_folder,
            'total_files': len(self.scanner.files_data),
            'total_size_mb': self.scanner.total_size / 1024 / 1024,
            'junk_count': len(self.junk_suggestions),
            'duplicate_count': len(self.scanner.duplicates)
        }
        # In a real app we'd pass actual chart paths from the GUI
        return self.report_generator.generate(
            stats, 
            security_risks=self.security_risks,
            archive_suggestions=self.archive_suggestions
        )

    def reset_before_snapshot(self):
        """Manually reset the 'Before' state to the current state."""
        if self.scanner.files_data:
            self.before_snapshot = copy.deepcopy(self.scanner.files_data)


if __name__ == '__main__':
    os.environ['QT_QPA_PLATFORM'] = 'wayland'
    app = QApplication(sys.argv)
    app.setStyle('Fusion')
    backend = AIOrganizerBackend()
    gui = AIOrganizerGUI(backend)
    gui.show()
    sys.exit(app.exec_())
