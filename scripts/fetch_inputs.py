"""Fetch only pinned inputs and the two selected author source files."""
import concurrent.futures
import hashlib
import json
from pathlib import Path
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
inputs = json.loads((ROOT / 'data/input-manifest.json').read_text())
source = json.loads((ROOT / 'data/source-manifest.json').read_text())
rows = [{'path': row['file'], 'url': row['url'], 'sha256': row['sha256']} for row in inputs['files']]
for row in source['files']:
    if row['path'] in {'src/datasets.py', 'src/utils.py'}:
        rows.append({'path': 'sources/code-as-explanations/' + row['path'],
                     'url': 'https://raw.githubusercontent.com/rajesh-lab/code-as-explanations/' + source['commit'] + '/' + row['path'],
                     'sha256': row['sha256']})


def fetch(row):
    path = ROOT / row['path']
    path.resolve().relative_to(ROOT.resolve())
    if path.exists(): body = path.read_bytes()
    else:
        with urllib.request.urlopen(row['url'], timeout=60) as response: body = response.read()
    if hashlib.sha256(body).hexdigest() != row['sha256']: raise ValueError('Pinned input mismatch: ' + row['path'])
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open('xb') as stream: stream.write(body)


with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool: list(pool.map(fetch, rows))
print('Verified', len(rows), 'pinned files; no model or provider calls.')
