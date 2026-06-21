import sys, os
os.environ['QT_QPA_PLATFORM'] = 'offscreen'
from PyQt5.QtWidgets import QApplication
from main import AIOrganizerBackend

app = QApplication(sys.argv)
backend = AIOrganizerBackend()
backend.current_folder = os.path.abspath('.')
backend.scanner.scan_directory(backend.current_folder)
backend.scanner.detect_duplicates()
backend.process_scanned_data()
print(f"OK — {backend.scanner.total_files} files, {len(backend.junk_suggestions)} junk suggestions, {len(backend.folder_suggestions)} restructure moves")
