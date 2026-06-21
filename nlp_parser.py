"""
Feature 9: Natural Language Command Bar
Parses natural language queries using regex and keyword matching.
"""
import re
import time
from pathlib import Path


class NLPParser:
    def __init__(self):
        self.history = []

    def parse(self, query, files_data):
        """Parse a natural language query and return results."""
        self.history.append(query)
        q = query.strip().lower()
        files = [f for f in files_data if not f.get('is_dir', False)]

        # "find all files not opened in X days/months/years"
        m = re.search(r'not\s+opened?\s+in\s+(\d+)\s*(day|month|year)', q)
        if m:
            num = int(m.group(1))
            unit = m.group(2)
            mult = {'day': 86400, 'month': 86400*30, 'year': 86400*365}
            threshold = time.time() - num * mult.get(unit, 86400)
            return [f for f in files if f.get('accessed_at', 0) < threshold]

        # "show all duplicates larger than X MB"
        m = re.search(r'duplicates?\s+larger\s+than\s+(\d+)\s*mb', q)
        if m:
            size = int(m.group(1)) * 1024 * 1024
            return [f for f in files if f.get('size', 0) > size]

        # "delete all temp files"
        if re.search(r'delete\s+all\s+temp', q):
            return [f for f in files if f.get('extension', '') in ['.tmp', '.temp', '.cache']]

        # "find all empty folders"
        if 'empty folder' in q:
            dirs = [f for f in files_data if f.get('is_dir', False)]
            empty = []
            for d in dirs:
                p = Path(d['path'])
                try:
                    if p.exists() and not any(p.iterdir()):
                        empty.append(d)
                except PermissionError:
                    pass
            return empty

        # "show files created in [month/year]"
        m = re.search(r'created\s+in\s+(\w+)\s*(\d{4})?', q)
        if m:
            month_str = m.group(1)
            year_str = m.group(2)
            months = {'january':1,'february':2,'march':3,'april':4,'may':5,'june':6,
                      'july':7,'august':8,'september':9,'october':10,'november':11,'december':12}
            month_num = months.get(month_str)
            results = []
            for f in files:
                from datetime import datetime
                try:
                    dt = datetime.fromtimestamp(f.get('created_at', 0))
                    if month_num and dt.month == month_num:
                        if year_str is None or dt.year == int(year_str):
                            results.append(f)
                    elif year_str and dt.year == int(year_str):
                        results.append(f)
                except (OSError, ValueError):
                    pass
            return results

        # "how much space can I free"
        if 'space' in q and 'free' in q:
            junk = sum(f.get('size', 0) for f in files if f.get('importance') == 'Junk')
            return [{'summary': f"You can free approximately {junk/1024/1024:.1f} MB"}]

        # "what are my biggest files"
        if 'biggest' in q or 'largest' in q:
            return sorted(files, key=lambda x: x.get('size', 0), reverse=True)[:10]

        # "find all [extension] files"
        m = re.search(r'find\s+all\s+\.?(\w+)\s+files?', q)
        if m:
            ext = '.' + m.group(1).lower()
            return [f for f in files if f.get('extension', '').lower() == ext]

        return None  # not understood
