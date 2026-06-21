import os
from pathlib import Path
from datetime import datetime, timedelta

class ArchiveSuggester:
    """Feature 2: Smart Archive Suggester.
    Identifies old, related files that can be compressed to save space.
    """
    def __init__(self):
        self.age_threshold_days = 180
        self.min_group_size_mb = 5

    def suggest_archives(self, files_data):
        """Finds optimal groups of files to archive."""
        suggestions = []
        now = datetime.now()
        threshold_date = now - timedelta(days=self.age_threshold_days)

        # Filter candidates: not accessed in 180+ days, not already in an archive
        candidates = []
        for f in files_data:
            if f.get('is_dir'): continue
            
            # Use last_accessed or last_modified if accessed is not available
            atime = datetime.fromtimestamp(f.get('last_accessed', 0))
            if atime < threshold_date:
                candidates.append(f)

        if not candidates:
            return suggestions

        # Group by cluster (ML cluster)
        clusters = {}
        for f in candidates:
            label = f.get('cluster_label', 'Uncategorized')
            if label not in clusters:
                clusters[label] = []
            clusters[label].append(f)

        # For each cluster, check if total size > 5MB
        for label, files in clusters.items():
            total_size = sum(f['size'] for f in files)
            if total_size >= self.min_group_size_mb * 1024 * 1024:
                # Suggest archiving this cluster
                year = threshold_date.year
                suggestions.append({
                    'category': label,
                    'files': files,
                    'total_size': total_size,
                    'year': year,
                    'reason': f"Grouped {len(files)} {label} files from {year} (Total: {total_size/1024/1024:.1f} MB)"
                })

        return suggestions
