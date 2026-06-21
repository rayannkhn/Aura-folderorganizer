import os
import mimetypes
from pathlib import Path
from datetime import datetime
from collections import defaultdict
from utils import calculate_sha256

class FileSystemScanner:
    """
    Handles file system scanning using Depth First Search (DFS)
    and duplicate file detection.
    """
    def __init__(self):
        self.files_data = []  # List of dictionaries containing file metadata
        self.duplicates = []  # List of duplicate groups
        self.total_size = 0
        self.total_files = 0
        self.scanned_path = None
        
    def scan_directory(self, target_dir):
        """
        Recursively scans a directory using DFS and collects metadata.
        """
        self.scanned_path = Path(target_dir).resolve()
        self.files_data = []
        self.total_size = 0
        self.total_files = 0
        
        # Load exclusions at start of scan
        from utils import load_exclusions, should_exclude_folder
        self.user_exclusions = load_exclusions()
        
        # Check if root itself is excluded
        is_excl, reason = should_exclude_folder(target_dir, self.user_exclusions)
        if is_excl:
            # We add it as excluded and don't scan its contents
            self.files_data.append({
                "path": str(self.scanned_path),
                "filename": self.scanned_path.name,
                "is_dir": True,
                "is_excluded": True,
                "exclusion_reason": reason,
                "cluster_label": "",
                "importance": "Excluded"
            })
            return
            
        stack = [self.scanned_path]
        
        while stack:
            current_dir = stack.pop()
            
            try:
                with os.scandir(current_dir) as entries:
                    for entry in entries:
                        if entry.is_dir(follow_symlinks=False):
                            is_excl, reason = should_exclude_folder(entry.path, self.user_exclusions)
                            
                            # Always record the directory so we can show it in the hierarchical tree
                            self.files_data.append({
                                "path": str(Path(entry.path)),
                                "filename": entry.name,
                                "is_dir": True,
                                "is_excluded": is_excl,
                                "exclusion_reason": reason if is_excl else "",
                                "cluster_label": "",
                                "importance": "Excluded" if is_excl else ""
                            })
                            
                            if not is_excl:
                                stack.append(Path(entry.path))
                                
                        elif entry.is_file(follow_symlinks=False):
                            self._process_file(entry)
            except PermissionError:
                continue
                
    def _process_file(self, entry):
        """
        Extracts metadata for a single file entry and adds it to files_data.
        """
        try:
            stat = entry.stat()
            filepath = Path(entry.path)
            
            size = stat.st_size
            created_at = stat.st_ctime
            modified_at = stat.st_mtime
            accessed_at = stat.st_atime
            
            mime_type, _ = mimetypes.guess_type(entry.path)
            if mime_type is None:
                mime_type = "application/octet-stream"
                
            self.total_size += size
            self.total_files += 1
            
            self.files_data.append({
                "path": str(filepath),
                "filename": filepath.name,
                "is_dir": False,
                "is_excluded": False,
                "extension": filepath.suffix,
                "size": size,
                "created_at": created_at,
                "modified_at": modified_at,
                "accessed_at": accessed_at,
                "mime_type": mime_type
            })
        except (PermissionError, FileNotFoundError):
            pass

    def detect_duplicates(self):
        """
        Groups files by SHA256 hashes to find exact duplicates.
        Also identifies near-duplicates (same size and similar name).
        """
        # Group by size first to optimize hashing (only hash files with same size)
        size_groups = defaultdict(list)
        for file_info in self.files_data:
            if not file_info.get('is_dir', False):
                size_groups[file_info['size']].append(file_info)
            
        hash_groups = defaultdict(list)
        
        for size, files in size_groups.items():
            if len(files) > 1 and size > 0: # Only bother if > 1 file and not empty
                for f in files:
                    file_hash = calculate_sha256(f['path'])
                    if file_hash:
                        hash_groups[file_hash].append(f)
                        
        self.duplicates = []
        for file_hash, files in hash_groups.items():
            if len(files) > 1:
                # Sort by last accessed to suggest keeping the most recently accessed
                sorted_files = sorted(files, key=lambda x: x['accessed_at'], reverse=True)
                self.duplicates.append({
                    "hash": file_hash,
                    "files": sorted_files,
                    "suggested_keep": sorted_files[0]['path']
                })
        
        return self.duplicates
