import re
import os
from pathlib import Path

class SecurityScanner:
    """Feature 1: Privacy & Security Scanner.
    Analyzes file contents for sensitive data using regex patterns.
    """
    def __init__(self):
        self.patterns = {
            'Password/Secret': re.compile(r'(password|passwd|pwd|secret|auth_token)\s*[:=]\s*["\']?([a-zA-Z0-9!@#$%^&*()_+]{4,})["\']?', re.IGNORECASE),
            'API Key': re.compile(r'(api_key|apikey|access_token)\s*[:=]\s*["\']?([a-zA-Z0-9_\-]{16,})["\']?', re.IGNORECASE),
            'Stripe Key': re.compile(r'(pk_live_|sk_live_)[a-zA-Z0-9]{24}'),
            'AWS Key': re.compile(r'AKIA[0-9A-Z]{16}'),
            'Credit Card': re.compile(r'\b\d{4}[- ]?\d{4}[- ]?\d{4}[- ]?\d{4}\b'),
            'Pakistani CNIC': re.compile(r'\b\d{5}-\d{7}-\d{1}\b'),
            'Email': re.compile(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'),
            'Phone': re.compile(r'\b(?:\+92|0)?3[0-9]{2}[- ]?[0-9]{7}\b'), # Pakistani mobile format
            'Private Key': re.compile(r'-----BEGIN (?:RSA |EC |)PRIVATE KEY-----')
        }
        self.scannable_extensions = {'.txt', '.csv', '.json', '.env', '.log', '.xml', '.yaml', '.yml', '.config', '.md', '.py', '.js', '.html'}

    def scan_file(self, file_path):
        """Scans a single file for sensitive patterns."""
        results = []
        ext = Path(file_path).suffix.lower()
        
        if ext not in self.scannable_extensions:
            return results

        if os.path.getsize(file_path) > 10 * 1024 * 1024: # Skip files > 10MB
            return results

        try:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read()
                for label, pattern in self.patterns.items():
                    matches = pattern.findall(content)
                    if matches:
                        severity = 'Critical' if label in ['Password/Secret', 'API Key', 'Stripe Key', 'AWS Key', 'Private Key', 'Credit Card'] else 'Warning'
                        results.append({
                            'type': label,
                            'matches_count': len(matches),
                            'severity': severity
                        })
        except Exception as e:
            print(f"Error scanning {file_path}: {e}")
            
        return results

    def scan_all(self, files_data):
        """Scans all files in the provided list."""
        security_risks = []
        for f in files_data:
            if not f.get('is_dir'):
                risks = self.scan_file(f['path'])
                if risks:
                    security_risks.append({
                        'file': f,
                        'risks': risks
                    })
        return security_risks
