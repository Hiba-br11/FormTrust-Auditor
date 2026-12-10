#!/usr/bin/env python3
import subprocess
import sys

try:
    # Try using poppler utilities
    result = subprocess.run(['pdftotext', '-'], input=open('FormTrust_Auditor_Repartition_taches.pdf', 'rb').read(),
                          capture_output=True, text=True)
    if result.returncode == 0:
        print(result.stdout)
        sys.exit(0)
except FileNotFoundError:
    pass

# Try psutil to extract from memory if that's where the file is loaded
try:
    import PyPDF2
    with open('FormTrust_Auditor_Repartition_taches.pdf', 'rb') as f:
        reader = PyPDF2.PdfReader(f)
        for page in reader.pages:
            text = page.extract_text()
            if text:
                print(text)
    sys.exit(0)
except Exception as e:
    print(f"Error: {e}", file=sys.stderr)
    sys.exit(1)
