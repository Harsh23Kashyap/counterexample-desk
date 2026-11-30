"""Check personal review queues against saved evidence, with optional bounded replay."""
import argparse
import hashlib
import json
from pathlib import Path
import collect
import execution
import native_adapter
import review

ROOT = Path(__file__).resolve().parent
DISPOSITIONS = {'investigate', 'parser_fragility', 'target_disagreement', 'uncertain'}


def verify(value, cohort, study, study_hash):
    if not isinstance(value, dict) or set(value) != {'schema', 'study_sha256', 'created_at', 'items'}:
        raise ValueError('Unexpected review queue fields')
    if value['schema'] != 'counterexample-desk-triage-v1' or value['study_sha256'] != study_hash:
        raise ValueError('Queue belongs to another study')
    if not isinstance(value['created_at'], str) or len(value['created_at']) > 40:
        raise ValueError('Invalid personal export timestamp')
    if not isinstance(value['items'], list) or len(value['items']) > 1536:
        raise ValueError('Queue must contain at most 1,536 saved comparisons')
    seen = set()
    for item in value['items']:
        if not isinstance(item, dict) or set(item) != {'review', 'disposition', 'note'}:
            raise ValueError('Unexpected personal review fields')
        if not isinstance(item['disposition'], str) or item['disposition'] not in DISPOSITIONS:
            raise ValueError('Unknown personal disposition')
        if not isinstance(item['note'], str) or len(item['note']) > 1600:
            raise ValueError('Keep each personal note within 1,600 characters')
        saved = review.verify(item['review'], cohort, study, study_hash)
        identity = (saved['case_id'], saved['candidate_id'], saved['variant_index'])
        if identity in seen:
            raise ValueError('Duplicate comparison in queue')
        seen.add(identity)
    return value


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('manifest', type=Path)
    parser.add_argument('--replay', action='store_true')
    args = parser.parse_args()
    if args.manifest.stat().st_size > 8 * 1024 * 1024:
        raise ValueError('Queue file exceeds 8 MiB')
    first = json.loads((ROOT / 'results/first-output-manifest.json').read_text())
    for name, digest in first['files'].items():
        if hashlib.sha256((ROOT / name).read_bytes()).hexdigest() != digest:
            raise ValueError('First output changed: ' + name)
    body = (ROOT / 'results/study.json').read_bytes()
    study = json.loads(body)
    cohort = json.loads((ROOT / 'data/cohort.json').read_text())
    value = verify(json.loads(args.manifest.read_text()), cohort, study, review.digest(body))
    report = {'source_verified': True, 'comparisons': len(value['items']),
              'target_model_calls': 0, 'personal_notes_change_scientific_results': False}
    if args.replay:
        collect.verify_freeze()
        native = native_adapter.load()
        rows = []
        for item in value['items']:
            saved = item['review']
            candidate = next(row for row in study['programs'] if row['call_id'] == saved['candidate_id'])
            fresh = [execution.run(candidate['code'], native['process_input'](text, 'lukaemon/bbh', saved['task']))
                     for text in saved['inputs']]
            rows.append({'case_id': saved['case_id'], 'candidate_id': saved['candidate_id'],
                         'variant_index': saved['variant_index'], 'execution_equal': fresh == saved['execution']})
        report['fresh_replay'] = rows
        report['all_execution_records_equal'] = all(row['execution_equal'] for row in rows)
        if not report['all_execution_records_equal']:
            raise RuntimeError('Fresh queue replay differs; saved records remain unchanged')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
