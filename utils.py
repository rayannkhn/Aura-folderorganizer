import os
import hashlib
import json
from pathlib import Path

# Configuration constants
APP_DATA_DIR = Path.home() / ".ai_organizer"
PREFERENCES_FILE = APP_DATA_DIR / "user_preferences.json"
EXCLUSIONS_FILE = APP_DATA_DIR / "exclusions.json"

def setup_app_data_dir():
    """Ensures the application data directory and config files exist."""
    if not APP_DATA_DIR.exists():
        APP_DATA_DIR.mkdir(parents=True, exist_ok=True)
    if not PREFERENCES_FILE.exists():
        with open(PREFERENCES_FILE, "w") as f:
            json.dump({"decisions": [], "learning_log": []}, f, indent=4)
    if not EXCLUSIONS_FILE.exists():
        with open(EXCLUSIONS_FILE, "w") as f:
            json.dump([], f, indent=4)

def load_exclusions():
    if EXCLUSIONS_FILE.exists():
        try:
            with open(EXCLUSIONS_FILE, "r") as f:
                return json.load(f)
        except json.JSONDecodeError:
            return []
    return []

def save_exclusions(exclusions):
    with open(EXCLUSIONS_FILE, "w") as f:
        json.dump(exclusions, f, indent=4)

def should_exclude_folder(folder_path, user_exclusions):
    """
    Returns (True, reason) if the folder should be excluded, else (False, "").
    """
    path_obj = Path(folder_path).resolve()
    path_str = str(path_obj)
    
    # 1. Check user exclusions (if path starts with any user excluded path)
    for excl in user_exclusions:
        if path_str.startswith(str(Path(excl).resolve())):
            return True, "User Excluded"
            
    # 2. System directories
    system_dirs = ['/etc', '/usr', '/sys', '/proc', '/boot']
    for sys_dir in system_dirs:
        if path_str.startswith(sys_dir):
            return True, "System Directory"
            
    # 3. App directory
    if path_str.startswith(str(APP_DATA_DIR.resolve())):
        return True, "App Data Directory"
        
    # 4. Folder name blacklist
    bad_names = {'node_modules', 'venv', 'env', '.venv', '__pycache__', '.git', 'dist', 'build', 'target'}
    if path_obj.name in bad_names:
        return True, f"Blacklisted Folder ({path_obj.name})"
        
    # 5. Project markers inside the folder
    project_markers = ['.git', 'requirements.txt', 'package.json', 'pom.xml', 'Makefile', 'Cargo.toml', 'main.py', 'index.py', '.env']
    try:
        # Check if any marker exists in the directory
        for marker in project_markers:
            if (path_obj / marker).exists():
                return True, f"Project Directory ({marker} found)"
    except PermissionError:
        return True, "Permission Denied"
        
    return False, ""

def calculate_sha256(filepath, chunk_size=8192):
    """
    Calculates the SHA256 hash of a file.
    
    Args:
        filepath (str or Path): Path to the file.
        chunk_size (int): Size of chunks to read into memory.
        
    Returns:
        str: Hex digest of the file's SHA256 hash.
    """
    sha256_hash = hashlib.sha256()
    try:
        with open(filepath, "rb") as f:
            for byte_block in iter(lambda: f.read(chunk_size), b""):
                sha256_hash.update(byte_block)
        return sha256_hash.hexdigest()
    except Exception as e:
        # E.g. permission error, file locked
        return None

def get_file_extension_numeric(ext):
    """
    Encodes file extensions into numeric values for ML algorithms.
    """
    ext = ext.lower()
    # Simple mapping, can be expanded or dynamically generated
    categories = {
        'document': ['.doc', '.docx', '.pdf', '.txt', '.rtf', '.odt', '.csv', '.xlsx', '.ppt', '.pptx'],
        'media': ['.jpg', '.jpeg', '.png', '.gif', '.mp4', '.avi', '.mp3', '.wav', '.mkv', '.mov'],
        'code': ['.py', '.js', '.html', '.css', '.cpp', '.c', '.java', '.go', '.rs', '.json', '.xml', '.yml'],
        'archive': ['.zip', '.tar', '.gz', '.rar', '.7z', '.bz2'],
        'executable': ['.exe', '.sh', '.bat', '.bin', '.app', '.msi']
    }
    
    if ext in categories['document']: return 1
    if ext in categories['media']: return 2
    if ext in categories['code']: return 3
    if ext in categories['archive']: return 4
    if ext in categories['executable']: return 5
    return 0 # Unknown or other
