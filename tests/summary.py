"""A short report on the Actions run page."""
import json
from pathlib import Path

data = json.loads(Path('public/feed.json').read_text(encoding='utf-8'))
rows = data['items']
certs = [row for row in rows if row['tag'] == 'Free certificate']
print('## Orbit feed for', data['date'], '(India)')
print('\n| Section | Listings |\n| --- | ---: |')
for kind, title in enumerate(('Internships', 'Free learning', 'Tech news', 'Student programs')):
    count = sum(row['k'] == kind for row in rows)
    print(f'| {title} | {count} |')
print()
print(f"{len(certs)} free certificates across {len({r['x'] for r in certs})} providers.")
print()
print('Unavailable or cached sources', ', '.join(data['failed']) or '— none')
