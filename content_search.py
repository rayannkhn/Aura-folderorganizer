import os
from pathlib import Path
import PyPDF2
import docx

class ContentSearcher:
    """Feature 5: Content Based Search.
    Searches for keywords inside file contents of various types.
    """
    def __init__(self):
        self.text_extensions = {'.txt', '.csv', '.log', '.json', '.xml', '.yaml', '.yml', '.md', '.py', '.js', '.html', '.css'}
        self.max_file_size = 50 * 1024 * 1024 # 50MB limit

    def search_in_file(self, file_path, keywords):
        """Searches for multiple keywords in a single file."""
        results = []
        ext = Path(file_path).suffix.lower()
        
        if os.path.getsize(file_path) > self.max_file_size:
            return results

        try:
            content = ""
            if ext in self.text_extensions:
                with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                    # Search line by line to get context
                    for line_num, line in enumerate(f, 1):
                        match_found = True
                        for kw in keywords:
                            if kw.lower() not in line.lower():
                                match_found = False
                                break
                        if match_found:
                            results.append({
                                'line_num': line_num,
                                'context': line.strip()
                            })
            elif ext == '.pdf':
                with open(file_path, 'rb') as f:
                    pdf = PyPDF2.PdfReader(f)
                    for i in range(len(pdf.pages)):
                        text = pdf.pages[i].extract_text()
                        if text:
                            lines = text.split('\n')
                            for line_num, line in enumerate(lines, 1):
                                match_found = True
                                for kw in keywords:
                                    if kw.lower() not in line.lower():
                                        match_found = False
                                        break
                                if match_found:
                                    results.append({
                                        'line_num': f"Page {i+1}, Line {line_num}",
                                        'context': line.strip()
                                    })
            elif ext == '.docx':
                doc = docx.Document(file_path)
                for i, para in enumerate(doc.paragraphs, 1):
                    match_found = True
                    for kw in keywords:
                        if kw.lower() not in para.text.lower():
                            match_found = False
                            break
                    if match_found:
                        results.append({
                            'line_num': i,
                            'context': para.text.strip()
                        })
        except Exception as e:
            print(f"Error searching in {file_path}: {e}")

        return results

    def search_all(self, files_data, query):
        """Parses query and searches all files."""
        # Handle "keyword1 AND keyword2"
        keywords = [kw.strip() for kw in query.lower().split('and')]
        
        search_results = []
        for f in files_data:
            if f.get('is_dir'): continue
            
            matches = self.search_in_file(f['path'], keywords)
            if matches:
                search_results.append({
                    'file': f,
                    'matches': matches
                })
        return search_results
