import os
from pathlib import Path

class BackupSuggester:
    """Feature 3: Cloud Backup Suggester.
    Categorizes files into backup priorities and generates backup scripts.
    """
    def __init__(self):
        self.critical_exts = {'.pdf', '.doc', '.docx', '.txt', '.xlsx', '.pptx', '.env', '.json'}
        self.optional_exts = {'.jpg', '.png', '.mp4', '.mp3', '.mov', '.zip', '.tar', '.gz'}
        self.ignore_exts = {'.tmp', '.cache', '.log', '.pyc', '.git'}

    def analyze_backup_needs(self, files_data):
        """Categorizes files into Critical, Optional, and Not Needed."""
        results = {
            'Critical': [],
            'Optional': [],
            'Not Needed': [],
            'TotalSize_Critical': 0,
            'TotalSize_Optional': 0
        }

        for f in files_data:
            if f.get('is_dir'): continue
            
            ext = Path(f['path']).suffix.lower()
            importance = f.get('importance', 'Normal')
            
            # Rules
            if importance == 'Junk' or ext in self.ignore_exts:
                results['Not Needed'].append(f)
            elif ext in self.critical_exts or importance == 'High':
                results['Critical'].append(f)
                results['TotalSize_Critical'] += f['size']
            elif ext in self.optional_exts:
                results['Optional'].append(f)
                results['TotalSize_Optional'] += f['size']
            else:
                # Default to optional if not sure
                results['Optional'].append(f)
                results['TotalSize_Optional'] += f['size']

        return results

    def generate_script(self, critical_files, dest_path):
        """Generates a cross-platform backup script."""
        # Create a list of file paths
        file_list_path = "backup_files.txt"
        with open(file_list_path, 'w') as f:
            for file in critical_files:
                f.write(file['path'] + '\n')

        # Shell script (Linux/macOS)
        sh_content = f"""#!/bin/bash
# AI File Organizer - Backup Script (Linux/macOS)
DEST="{dest_path}"
mkdir -p "$DEST"
rsync -av --files-from={file_list_path} / "$DEST"
echo "Backup complete!"
"""
        
        # Batch script (Windows)
        bat_content = f"""@echo off
:: AI File Organizer - Backup Script (Windows)
set DEST={dest_path}
if not exist "%DEST%" mkdir "%DEST%"
for /f "tokens=*" %%i in ({file_list_path}) do (
    robocopy "%%~dpi." "%DEST%" "%%~nxi" /Z /R:5 /W:5
)
echo Backup complete!
pause
"""
        
        with open('backup.sh', 'w') as f:
            f.write(sh_content)
        
        with open('backup.bat', 'w') as f:
            f.write(bat_content)

        return 'backup.sh', 'backup.bat'
