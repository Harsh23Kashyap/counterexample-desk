"""Serial collection with immutable response receipts and an explicit freeze gate."""
import datetime
import hashlib
import json
from pathlib import Path
import sys
import urllib.request
import requests_plan

ROOT = Path(__file__).resolve().parent


def verify_freeze():
    frozen = json.loads((ROOT/'results/freeze.json').read_text())
    if frozen['python_version']!=sys.version:
        raise ValueError('Python runtime changed')
    for name, digest in frozen['files'].items():
        if hashlib.sha256((ROOT/name).read_bytes()).hexdigest()!=digest:
            raise ValueError('Frozen input changed: '+name)
    return frozen


def save_once(path, value):
    with path.open('x') as stream:
        json.dump(value, stream, indent=2, ensure_ascii=False)
        stream.write('\n')


def collect_plan(plan, directory, transport):
    directory.mkdir(parents=True, exist_ok=True)
    records = []
    for call in plan:
        path = directory/(call['call_id']+'.json')
        if path.exists():
            record = json.loads(path.read_text())
            if record['request_sha256']!=call['request_sha256']:
                raise ValueError('Existing response request mismatch')
            records.append(record)
            continue
        failure = directory/(call['call_id']+'.transport-failure.json')
        if failure.exists():
            raise RuntimeError('Transport failure requires explicit prospective resumption review: '+call['call_id'])
        if (directory/(call['call_id']+'.response.bin')).exists():
            raise RuntimeError('Unindexed raw response retained; reconcile without another model call: '+call['call_id'])
        try:
            raw = transport(call['request'])
        except Exception as error:
            save_once(failure, {'call_id':call['call_id'],'request_sha256':call['request_sha256'],
                                'recorded':datetime.datetime.now(datetime.timezone.utc).isoformat(),
                                'error_type':type(error).__name__,'error':str(error)[:500]})
            raise
        # Save the original bytes before parsing so malformed outputs cannot disappear.
        raw_path = directory/(call['call_id']+'.response.bin')
        with raw_path.open('xb') as stream:
            stream.write(raw)
        try:
            response = json.loads(raw)
        except (ValueError,UnicodeError):
            response = {'message':{'content':''},'invalid_response_json':True}
        if not isinstance(response,dict):
            response = {'message':{'content':''},'invalid_response_schema':True}
        if not isinstance(response.get('message'),dict) or not isinstance(response['message'].get('content'),str):
            response = {**response,'message':{'content':''},'invalid_response_schema':True}
        record = {'call_id':call['call_id'],'request_sha256':call['request_sha256'],
                  'recorded':datetime.datetime.now(datetime.timezone.utc).isoformat(),
                  'raw_sha256':hashlib.sha256(raw).hexdigest(),'raw_bytes':len(raw),'response':response}
        save_once(path,record)
        records.append(record)
        print('saved',len(records),'/',len(plan),flush=True)
    return records


def ollama(request):
    body = json.dumps(request).encode()
    req = urllib.request.Request('http://127.0.0.1:11434/api/chat',data=body,headers={'Content-Type':'application/json'})
    with urllib.request.urlopen(req,timeout=600) as response:
        return response.read()


def main():
    verify_freeze()
    manifest = json.loads((ROOT/'data/model-manifest.json').read_text())
    version = json.load(urllib.request.urlopen('http://127.0.0.1:11434/api/version',timeout=10))
    if version['version']!=manifest['runtime_version']:
        raise ValueError('Ollama runtime version changed')
    tags = json.load(urllib.request.urlopen('http://127.0.0.1:11434/api/tags',timeout=10))
    installed = next(row for row in tags['models'] if row['name']==manifest['model'])
    if installed['digest']!=manifest['digest']:
        raise ValueError('Installed model digest changed')
    show_request=urllib.request.Request('http://127.0.0.1:11434/api/show',data=json.dumps({'model':manifest['model']}).encode(),headers={'Content-Type':'application/json'})
    show=json.load(urllib.request.urlopen(show_request,timeout=10))
    if hashlib.sha256(show['template'].encode()).hexdigest()!=manifest['template_sha256']:
        raise ValueError('Model chat template changed')
    if requests_plan.identity(show['model_info'])!=manifest['model_info_sha256']:
        raise ValueError('Model metadata changed')
    cohort = json.loads((ROOT/'data/cohort.json').read_text())
    target_plan = requests_plan.targets(cohort,manifest)
    registered = json.loads((ROOT/'data/target-request-plan.json').read_text())
    if target_plan!=registered:
        raise ValueError('Target plan changed')
    target_records = collect_plan(target_plan,ROOT/'results/raw',ollama)
    code_plan = requests_plan.code_requests(cohort,manifest,target_records)
    code_path = ROOT/'results/code-request-plan.json'
    if code_path.exists():
        if json.loads(code_path.read_text())!=code_plan:
            raise ValueError('Code plan changed')
    else:
        save_once(code_path,code_plan)
    collect_plan(code_plan,ROOT/'results/raw',ollama)
    save_once(ROOT/'results/collection-complete.json',{'target_calls':384,'code_calls':12,
              'recorded':datetime.datetime.now(datetime.timezone.utc).isoformat(),
              'scope':'Collection completed; natural outcomes not analyzed by collector.'})


if __name__=='__main__':
    main()
