"""
Feature 8: Smart Rename Suggestions
Detects badly named files and suggests cleaner names based on
file type, folder context, and creation date.
"""
import re
from pathlib import Path
from datetime import datetime

# Common English words for the "real word" check (small sample)
_COMMON_WORDS = {
    'the', 'be', 'to', 'of', 'and', 'a', 'in', 'that', 'have', 'it', 'for',
    'not', 'on', 'with', 'he', 'as', 'you', 'do', 'at', 'this', 'but', 'his',
    'by', 'from', 'they', 'we', 'say', 'her', 'she', 'or', 'an', 'will', 'my',
    'one', 'all', 'would', 'there', 'their', 'what', 'so', 'up', 'out', 'if',
    'about', 'who', 'get', 'which', 'go', 'me', 'file', 'report', 'document',
    'image', 'photo', 'video', 'project', 'data', 'test', 'note', 'notes',
    'resume', 'letter', 'budget', 'plan', 'list', 'log', 'config', 'readme',
    'index', 'main', 'app', 'home', 'page', 'screen', 'view', 'model',
}

# Patterns that indicate a bad name
_BAD_PATTERNS = [
    re.compile(r'^untitled', re.IGNORECASE),
    re.compile(r'\bcopy\b', re.IGNORECASE),
    re.compile(r'\b(final|FINAL)\b'),
    re.compile(r'\bnew\b', re.IGNORECASE),
    re.compile(r'\btemp\b', re.IGNORECASE),
    re.compile(r'^\d+$'),                           # numbers only
    re.compile(r'^IMG_\d{8}', re.IGNORECASE),       # timestamp IMG
    re.compile(r'^DSC_?\d+', re.IGNORECASE),        # camera DSC
    re.compile(r'^Screenshot.*\d{4}', re.IGNORECASE),
    re.compile(r'_v\d+.*_v\d+', re.IGNORECASE),    # version spam
    re.compile(r'USE.THIS', re.IGNORECASE),
]

# Extension → human-readable type
_TYPE_NAMES = {
    '.pdf': 'document', '.doc': 'document', '.docx': 'document', '.txt': 'note',
    '.jpg': 'photo', '.jpeg': 'photo', '.png': 'image', '.gif': 'image',
    '.mp4': 'video', '.avi': 'video', '.mkv': 'video',
    '.mp3': 'audio', '.wav': 'audio',
    '.py': 'script', '.js': 'script', '.html': 'page', '.css': 'stylesheet',
    '.csv': 'data', '.xlsx': 'spreadsheet', '.pptx': 'presentation',
    '.zip': 'archive', '.tar': 'archive', '.gz': 'archive',
}


class SmartRenamer:
    def detect_bad_names(self, files_data):
        """
        Returns list of {file, old_name, suggested_name, reason}
        for files with bad names.
        """
        results = []
        file_items = [f for f in files_data if not f.get('is_dir', False)]

        for f in file_items:
            stem = Path(f['path']).stem
            ext = f.get('extension', '')
            reason = self._check_bad(stem)
            if reason:
                suggested = self._suggest_name(f, stem, ext)
                results.append({
                    'file': f,
                    'old_name': f['filename'],
                    'suggested_name': suggested,
                    'reason': reason,
                })
        return results

    def _check_bad(self, stem):
        """Returns a reason string if the name is bad, else None."""
        # Check against known bad patterns
        for pat in _BAD_PATTERNS:
            if pat.search(stem):
                return f"Name matches bad pattern: {pat.pattern}"

        # Check if less than 30% real English words
        words = re.findall(r'[a-zA-Z]+', stem.lower())
        if words:
            real_count = sum(1 for w in words if w in _COMMON_WORDS)
            ratio = real_count / len(words)
            if ratio < 0.3 and len(stem) > 5:
                return "Name contains mostly random characters"

        return None

    def _suggest_name(self, f, stem, ext):
        """Generate a clean suggested filename."""
        parent = Path(f['path']).parent.name.lower()
        type_name = _TYPE_NAMES.get(ext.lower(), 'file')

        # Use creation date
        try:
            dt = datetime.fromtimestamp(f.get('created_at', 0))
            date_str = dt.strftime('%Y-%m-%d')
        except (OSError, ValueError):
            date_str = 'undated'

        # Build: folder_type_date.ext  e.g. "documents_report_2024-01-15.pdf"
        clean_parent = re.sub(r'[^a-zA-Z0-9]', '_', parent)[:20]
        suggested = f"{clean_parent}_{type_name}_{date_str}{ext}"
        return suggested
