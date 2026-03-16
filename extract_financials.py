from rag.ingestion import extract_pages
from pathlib import Path

pdf_path = Path('report.pdf')
pages = extract_pages(pdf_path)

print('=== CONSOLIDATED FINANCIAL RESULTS ===\n')

# Collect all text
all_text = []
for page_num, text in pages:
    all_text.append(text)

full_text = '\n'.join(all_text)

# Find the consolidated statement section
if 'consolidated statement' in full_text.lower():
    idx = full_text.lower().find('consolidated statement')
    section = full_text[idx:idx+3000]
    print('CONSOLIDATED STATEMENT SECTION:')
    print(section)
    print('\n' + '='*70 + '\n')

# Search for specific income figures
import re
pattern = r'Total Income.*?(\d+,\d+|\d+).*?crore'
matches = re.finditer(pattern, full_text, re.IGNORECASE)
print('TOTAL INCOME FIGURES FOUND:')
for match in matches:
    print(f"  {match.group()}")
