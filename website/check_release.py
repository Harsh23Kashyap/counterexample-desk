"""Portable byte checks for publishing saved evidence, not a model rerun."""
import hashlib
import json
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
for name in ('freeze', 'first-output-manifest'):
    value = json.loads((ROOT / 'results' / (name + '.json')).read_text())
    for path, digest in value['files'].items():
        assert hashlib.sha256((ROOT / path).read_bytes()).hexdigest() == digest, path
for name in ('validation', 'reproduction'):
    assert json.loads((ROOT / 'results' / (name + '.json')).read_text())['passed']
print('Scientific input and first-output byte seals verified; no inference or fresh execution claimed.')
