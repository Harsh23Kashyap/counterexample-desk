"""Build the saved comparison desk without making model requests."""
import gzip
import hashlib
import json
from pathlib import Path
import shutil
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import review

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'website/data'


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    body = (json.dumps(value, ensure_ascii=False, separators=(',', ':')) + '\n').encode()
    path.write_bytes(gzip.compress(body, mtime=0) if path.suffix == '.gz' else body)


def main():
    import collect
    collect.verify_freeze()
    first = json.loads((ROOT / 'results/first-output-manifest.json').read_text())
    for name, digest in first['files'].items():
        assert hashlib.sha256((ROOT / name).read_bytes()).hexdigest() == digest, name
    for name in ('validation', 'reproduction'):
        assert json.loads((ROOT / 'results' / (name + '.json')).read_text())['passed']
    cohort = json.loads((ROOT / 'data/cohort.json').read_text())
    body = (ROOT / 'results/study.json').read_bytes()
    study = json.loads(body)
    digest = review.digest(body)
    index = []
    for case in cohort:
        pool = [row for row in study['programs'] if row['task'] == case['task']]
        records = [review.build(cohort, study, digest, case['id'], candidate['call_id'], variant)
                   for candidate in pool for variant in (1, 2)]
        write(DATA / 'cases' / (case['id'] + '.json.gz'), {'case': case, 'reviews': records})
        index.append({'id': case['id'], 'task': case['task'], 'split': case['split'],
                      'input': case['variants'][0]['input'], 'states': sorted({row['behavioral_state'] for row in records})})
    write(DATA / 'index.json', index)
    candidates = [{key: row[key] for key in ('call_id', 'task', 'code')} |
                  {'code_sha256': review.digest(row['code'].encode()) if row['code'] is not None else None,
                   'execution_counts': {status: sum(value['status'] == status for values in row['execution'].values() for value in values)
                                        for status in sorted({value['status'] for values in row['execution'].values() for value in values})}}
                  for row in study['programs']]
    chosen = json.loads((ROOT / 'analysis/illustration-selection.json').read_text())['chosen']
    opening = review.build(cohort, study, digest, chosen['case_id'], chosen['candidate_id'], chosen['variant_index'])
    write(DATA / 'overview.json', {'study_sha256': digest, 'summary': study['summary'], 'candidates': candidates,
                                  'opening': opening, 'illustration_scope': 'Post-run minimum hash among valid held-out augmented-selected program-only changes; not representative.'})
    print(json.dumps({'cases': len(index), 'comparisons': len(index) * 12, 'data_bytes': sum(p.stat().st_size for p in DATA.rglob('*') if p.is_file())}))


def release():
    target = ROOT / 'dist'
    if target.exists(): shutil.rmtree(target)
    target.mkdir()
    for name in ('index.html', 'style.css', 'app.js'):
        shutil.copy2(ROOT / 'website' / name, target / name)
    for name in ('data', 'fonts'):
        if (ROOT / 'website' / name).exists(): shutil.copytree(ROOT / 'website' / name, target / name)
    page = (target / 'index.html').read_text().replace('<!--EDITOR-->', (ROOT / 'website/editor.html').read_text())
    for asset in ('app.js', 'style.css'):
        version = hashlib.sha256((target / asset).read_bytes()).hexdigest()[:16]
        page = page.replace(asset + '"', asset + '?v=' + version + '"')
    (target / 'index.html').write_text(page)
    (target / '.nojekyll').touch()
    shutil.copy2(ROOT / 'website/404.html', target / '404.html')


if __name__ == '__main__':
    main()
    if (ROOT / 'website/index.html').exists(): release()
