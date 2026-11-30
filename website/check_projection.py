"""Compare every browser review against its source-bound canonical export."""
import gzip
import json
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import review
ROOT = Path(__file__).resolve().parents[1]
cohort = json.loads((ROOT / 'data/cohort.json').read_text())
body = (ROOT / 'results/study.json').read_bytes()
study = json.loads(body)
digest = review.digest(body)
count = 0
for case in cohort:
    value = json.loads(gzip.decompress((ROOT / 'website/data/cases' / (case['id'] + '.json.gz')).read_bytes()))
    assert value['case'] == case
    expected = [review.build(cohort, study, digest, case['id'], candidate['call_id'], variant)
                for candidate in study['programs'] if candidate['task'] == case['task'] for variant in (1, 2)]
    assert value['reviews'] == expected
    count += len(expected)
overview = json.loads((ROOT / 'website/data/overview.json').read_text())
assert overview['summary'] == study['summary'] and overview['study_sha256'] == digest
for candidate in overview['candidates']:
    source = next(row for row in study['programs'] if row['call_id'] == candidate['call_id'])
    assert candidate['code'] == source['code']
    assert candidate['code_sha256'] == (review.digest(source['code'].encode()) if source['code'] is not None else None)
print(json.dumps({'passed': True, 'cases': len(cohort), 'source_bound_comparisons': count, 'all_candidates': 12}))
