"""Bind the proposed cohort and verify task meaning before any model inference."""
import hashlib,json,sys
from pathlib import Path
import pyarrow.parquet as pq
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import tasks
import reference_tasks
manifest=json.loads((ROOT/'data/input-manifest.json').read_text())
for asset in manifest['files']:
    assert hashlib.sha256((ROOT/asset['file']).read_bytes()).hexdigest()==asset['sha256']
cohort=[]
for task in ['navigate','web_of_lies']:
    rows=pq.read_table(ROOT/'sources'/f'{task}.parquet').to_pylist()
    assert len(rows)==250
    assert rows==json.loads((ROOT/'sources'/f'bbh-bbh-{task}.json').read_text())['examples']
    for row in rows:
        assert tasks.answer(task,row['input'])==row['target']
        assert reference_tasks.answer(task,row['input'])==row['target']
    ordered=sorted(enumerate(rows),key=lambda pair:hashlib.sha256(('counterexample-desk-v1/'+task+'\0'+pair[1]['input']).encode()).hexdigest())[:64]
    for n,(position,row) in enumerate(ordered):
        items=[('original',row['input'])]+tasks.variants(task,row['input'])
        for name,text in items:
            assert tasks.answer(task,text)==reference_tasks.answer(task,text)==row['target']
        cohort.append({'task':task,'id':hashlib.sha256((task+'\0'+row['input']).encode()).hexdigest(),'publisher_position':position,'split':'train' if n<32 else 'test','target':row['target'],'variants':[{'kind':name,'input':text,'input_sha256':hashlib.sha256(text.encode()).hexdigest()}for name,text in items]})
assert len(cohort)==128 and len({c['id']for c in cohort})==128
(ROOT/'data/cohort.json').write_text(json.dumps(cohort,ensure_ascii=False,indent=2)+'\n')
(ROOT/'data/preflight.json').write_text(json.dumps({'passed':True,'publisher_queries_checked':500,'selected_queries':128,'train':64,'test':64,'variant_inputs_checked':384,'independent_task_oracles':2,'source_rows_equal':True,'cohort_sha256':hashlib.sha256((ROOT/'data/cohort.json').read_bytes()).hexdigest(),'natural_model_outputs_generated':0,'scope':'Input integrity and task-meaning preservation only; no target-model/program outcomes generated or selected.'},indent=2)+'\n')
print('Preflight passed:500publisher queries,128selected queries,384meaning-preserved inputs; no inference')
